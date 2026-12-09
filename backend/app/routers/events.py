"""Event creation (US-004).

POST /events validates the submitted details (lengths, capacity range, a start that is
still in the future in the event's own timezone) and assigns the new event a unique,
hard-to-guess public link (AC-009, AC-010, AC-011, NFR-007).
"""

import secrets
from datetime import datetime
from typing import Annotated
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_model import ApiModel
from app.auth import current_user, user_id
from app.database import get_db
from app.errors import (
    EVENT_CAPACITY_INVALID,
    EVENT_DESCRIPTION_TOO_LONG,
    EVENT_LOCATION_TOO_LONG,
    EVENT_START_IN_PAST,
    EVENT_TITLE_TOO_LONG,
)
from app.models import Event, User
from app.schemas import EventCreateRequest, EventResponse


class EventUpdateRequest(ApiModel):
    """What PATCH /events/{id} takes: any subset of an event's fields to change (FR-3).

    Every field is optional here (unlike EventCreateRequest): only the fields the
    organiser actually sends are changed, everything else on the event stays as it was.
    """

    title: str | None = None
    description: str | None = None
    location: str | None = None
    date: str | None = None
    time: str | None = None
    timezone: str | None = None
    capacity: int | None = None


def _owned_event(session: Session, user: User, event_id: str) -> Event:
    """The caller's own event by id, or a 404 (an organiser's event is invisible to
    anyone else, FR-3): never distinguishes "missing" from "not yours".
    """
    event = session.get(Event, event_id)
    if event is None or event.organiser_id != user_id(user):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found.")
    return event


router = APIRouter(prefix="/events", tags=["Events"])

TITLE_MAX_LENGTH = 120
DESCRIPTION_MAX_LENGTH = 2000
LOCATION_MAX_LENGTH = 200
CAPACITY_MIN = 1
CAPACITY_MAX = 1000
# Long enough to be unguessable (NFR-007): a public link is the only thing
# protecting the event page, so it must not be derivable from the event's id,
# title or creation order.
PUBLIC_TOKEN_BYTES = 32


def validate_event_fields(body: EventCreateRequest) -> None:
    """Raises the field-specific error (AC-010, AC-011) the fields fail, if any.

    Required-but-missing fields (title, location, date, time) are refused by
    EventCreateRequest itself (they are not optional there), with FastAPI's own
    clear, field-naming message (NFR-003); this only covers the checks a type alone
    cannot express.
    """
    if len(body.title) > TITLE_MAX_LENGTH:
        raise HTTPException(*EVENT_TITLE_TOO_LONG)
    if body.description is not None and len(body.description) > DESCRIPTION_MAX_LENGTH:
        raise HTTPException(*EVENT_DESCRIPTION_TOO_LONG)
    if len(body.location) > LOCATION_MAX_LENGTH:
        raise HTTPException(*EVENT_LOCATION_TOO_LONG)
    if body.capacity is not None and not (CAPACITY_MIN <= body.capacity <= CAPACITY_MAX):
        raise HTTPException(*EVENT_CAPACITY_INVALID)


def event_starts_in_the_future(date: str, time: str, timezone: str) -> bool:
    """Reads date/time in the event's own timezone (AC-009) and compares to now.

    Any unparsable date, time or timezone counts as "not in the future": a
    malformed value cannot be a valid future start either (AC-011).
    """
    try:
        naive = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
        starts_at = naive.replace(tzinfo=ZoneInfo(timezone))
    except (ValueError, ZoneInfoNotFoundError):
        return False
    return starts_at > datetime.now(starts_at.tzinfo)


def _unique_public_token(session: Session) -> str:
    """A fresh token, regenerated on the vanishingly unlikely chance of a collision
    (AC-009, NFR-007): each event's public link must be unique.
    """
    while True:
        token = secrets.token_urlsafe(PUBLIC_TOKEN_BYTES)
        if session.scalars(select(Event).where(Event.public_token == token)).first() is None:
            return token


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={
        EVENT_TITLE_TOO_LONG[0]: {"description": EVENT_TITLE_TOO_LONG[1]},
        EVENT_DESCRIPTION_TOO_LONG[0]: {"description": EVENT_DESCRIPTION_TOO_LONG[1]},
        EVENT_LOCATION_TOO_LONG[0]: {"description": EVENT_LOCATION_TOO_LONG[1]},
        EVENT_CAPACITY_INVALID[0]: {"description": EVENT_CAPACITY_INVALID[1]},
        EVENT_START_IN_PAST[0]: {"description": EVENT_START_IN_PAST[1]},
    },
)
def create_event(
    body: EventCreateRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EventResponse:
    validate_event_fields(body)
    if not event_starts_in_the_future(body.date, body.time, body.timezone):
        raise HTTPException(*EVENT_START_IN_PAST)
    event = Event(
        id=str(uuid4()),
        organiser_id=user_id(user),
        title=body.title,
        description=body.description,
        location=body.location,
        date=body.date,
        time=body.time,
        timezone=body.timezone,
        capacity=body.capacity,
        public_token=_unique_public_token(session),
    )
    session.add(event)
    session.commit()
    return EventResponse.model_validate(event)


@router.get("")
def list_events(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> list[EventResponse]:
    """The signed-in organiser's own events (FR-4, AC-007): an empty list is a
    normal, successful result, not an error.
    """
    events = session.scalars(select(Event).where(Event.organiser_id == user_id(user))).all()
    return [EventResponse.model_validate(event) for event in events]


@router.get("/{event_id}")
def get_event(
    event_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EventResponse:
    event = _owned_event(session, user, event_id)
    return EventResponse.model_validate(event)


@router.patch("/{event_id}")
def update_event(
    event_id: str,
    body: EventUpdateRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EventResponse:
    event = _owned_event(session, user, event_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(event, field, value)
    session.commit()
    return EventResponse.model_validate(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> None:
    event = _owned_event(session, user, event_id)
    session.delete(event)
    session.commit()
