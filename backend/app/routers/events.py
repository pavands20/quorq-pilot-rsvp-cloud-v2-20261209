"""Event creation (US-004).

POST /events validates the submitted details (lengths, capacity range, a start that is
still in the future in the event's own timezone) and assigns the new event a unique,
hard-to-guess public link (AC-009, AC-010, AC-011, NFR-007).
"""

import secrets
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import current_user, user_id
from app.database import get_db
from app.errors import (
    EVENT_CAPACITY_INVALID,
    EVENT_DESCRIPTION_TOO_LONG,
    EVENT_LOCATION_TOO_LONG,
    EVENT_NOT_FOUND,
    EVENT_RSVP_REOPEN_AFTER_START,
    EVENT_START_IN_PAST,
    EVENT_TITLE_TOO_LONG,
    PUBLIC_EVENT_NOT_FOUND,
)
from app.models import Event, User
from app.schemas import (
    EventCreateRequest,
    EventResponse,
    EventSummary,
    EventUpdateRequest,
    PublicEventResponse,
    RsvpStatusRequest,
    RsvpStatusResponse,
)


def _owned_event(session: Session, user: User, event_id: str) -> Event:
    """The caller's own event by id, or a 404 (an organiser's event is invisible to
    anyone else, AC-013, NFR-009): never distinguishes "missing" from "not yours".
    """
    event = session.get(Event, event_id)
    if event is None or event.organiser_id != user_id(user):
        raise HTTPException(*EVENT_NOT_FOUND)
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


def validate_event_values(
    title: str, description: str | None, location: str, capacity: int | None
) -> None:
    """Raises the field-specific error (AC-010, AC-011) the values fail, if any.

    Shared by creation and editing (AC-012): the same bounds apply whichever
    endpoint supplies the values, whether fresh from the request or merged with an
    existing event's unchanged fields.
    """
    if len(title) > TITLE_MAX_LENGTH:
        raise HTTPException(*EVENT_TITLE_TOO_LONG)
    if description is not None and len(description) > DESCRIPTION_MAX_LENGTH:
        raise HTTPException(*EVENT_DESCRIPTION_TOO_LONG)
    if len(location) > LOCATION_MAX_LENGTH:
        raise HTTPException(*EVENT_LOCATION_TOO_LONG)
    if capacity is not None and not (CAPACITY_MIN <= capacity <= CAPACITY_MAX):
        raise HTTPException(*EVENT_CAPACITY_INVALID)


def validate_event_fields(body: EventCreateRequest) -> None:
    """Raises the field-specific error (AC-010, AC-011) the fields fail, if any.

    Required-but-missing fields (title, location, date, time) are refused by
    EventCreateRequest itself (they are not optional there), with FastAPI's own
    clear, field-naming message (NFR-003); this only covers the checks a type alone
    cannot express.
    """
    validate_event_values(body.title, body.description, body.location, body.capacity)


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
        is_rsvp_open=True,
    )
    session.add(event)
    session.commit()
    return EventResponse.model_validate(event)


def _event_starts_at(event: Event) -> datetime:
    """The event's start, in its own timezone, falling back to the epoch for an
    unparsable value (it should never sort before every real date, but it also must
    never crash the listing): the same leniency `event_starts_in_the_future` applies.
    """
    try:
        naive = datetime.strptime(f"{event.date} {event.time}", "%Y-%m-%d %H:%M")
        return naive.replace(tzinfo=ZoneInfo(event.timezone))
    except (ValueError, ZoneInfoNotFoundError):
        return datetime.fromtimestamp(0, tz=UTC)


def _event_summary(event: Event) -> EventSummary:
    yes_count = sum(1 for rsvp in event.rsvps if rsvp.response == "yes")
    no_count = sum(1 for rsvp in event.rsvps if rsvp.response == "no")
    maybe_count = sum(1 for rsvp in event.rsvps if rsvp.response == "maybe")
    return EventSummary(
        id=event.id,
        title=event.title,
        date=event.date,
        time=event.time,
        timezone=event.timezone,
        yes_count=yes_count,
        no_count=no_count,
        maybe_count=maybe_count,
    )


@router.get("")
def list_events(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> list[EventSummary]:
    """The signed-in organiser's own events, upcoming first then past, each with its
    Yes/No/Maybe counts (AC-017): never another organiser's events (AC-018, NFR-009).

    Upcoming events are ordered soonest first; past events follow, most recently
    happened first. An empty list is a normal, successful result, not an error.
    """
    events = session.scalars(select(Event).where(Event.organiser_id == user_id(user))).all()
    now = datetime.now(UTC)
    upcoming = sorted(
        (event for event in events if _event_starts_at(event) > now), key=_event_starts_at
    )
    past = sorted(
        (event for event in events if _event_starts_at(event) <= now),
        key=_event_starts_at,
        reverse=True,
    )
    return [_event_summary(event) for event in [*upcoming, *past]]


@router.get(
    "/{event_id}",
    responses={
        EVENT_NOT_FOUND[0]: {"description": EVENT_NOT_FOUND[1]},
    },
)
def get_event(
    event_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EventResponse:
    event = _owned_event(session, user, event_id)
    return EventResponse.model_validate(event)


@router.patch(
    "/{event_id}",
    responses={
        EVENT_TITLE_TOO_LONG[0]: {"description": EVENT_TITLE_TOO_LONG[1]},
        EVENT_DESCRIPTION_TOO_LONG[0]: {"description": EVENT_DESCRIPTION_TOO_LONG[1]},
        EVENT_LOCATION_TOO_LONG[0]: {"description": EVENT_LOCATION_TOO_LONG[1]},
        EVENT_CAPACITY_INVALID[0]: {"description": EVENT_CAPACITY_INVALID[1]},
        EVENT_START_IN_PAST[0]: {"description": EVENT_START_IN_PAST[1]},
        EVENT_NOT_FOUND[0]: {"description": EVENT_NOT_FOUND[1]},
    },
)
def update_event(
    event_id: str,
    body: EventUpdateRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> EventResponse:
    """Applies the same validation rules as creation (AC-012) to any field sent, scoped
    to the caller's own event (AC-013): an event owned by another organiser is
    invisible, so it can never be reached to edit.

    Validates the merge of the sent fields with the event's current ones (not the
    sent fields alone): a field left out keeps its existing, already-valid value, so
    only what actually changes needs to pass.
    """
    event = _owned_event(session, user, event_id)
    updates = body.model_dump(exclude_unset=True)

    merged_title = updates.get("title", event.title)
    merged_description = updates.get("description", event.description)
    merged_location = updates.get("location", event.location)
    merged_capacity = updates.get("capacity", event.capacity)
    validate_event_values(merged_title, merged_description, merged_location, merged_capacity)

    merged_date = updates.get("date", event.date)
    merged_time = updates.get("time", event.time)
    merged_timezone = updates.get("timezone", event.timezone)
    if not event_starts_in_the_future(merged_date, merged_time, merged_timezone):
        raise HTTPException(*EVENT_START_IN_PAST)

    for field, value in updates.items():
        setattr(event, field, value)
    session.commit()
    return EventResponse.model_validate(event)


@router.patch(
    "/{event_id}/rsvp-status",
    responses={
        EVENT_NOT_FOUND[0]: {"description": EVENT_NOT_FOUND[1]},
        EVENT_RSVP_REOPEN_AFTER_START[0]: {"description": EVENT_RSVP_REOPEN_AFTER_START[1]},
    },
)
def set_rsvp_status(
    event_id: str,
    body: RsvpStatusRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> RsvpStatusResponse:
    """Closes or reopens RSVPs for the caller's own event (AC-031, AC-032), scoped to
    the caller's own event the same way every other `/events/{id}` route is
    (`_owned_event`): an event owned by another organiser is invisible, so it can
    never be reached to toggle (AC-031, AC-032 "non-owner" cases).

    Closing is always allowed (AC-031). Reopening is refused once the event's start
    time, read in its own timezone, has already passed (AC-032): a closed event past
    its start stays closed forever.
    """
    event = _owned_event(session, user, event_id)
    if body.status == "open":
        if not event_starts_in_the_future(event.date, event.time, event.timezone):
            raise HTTPException(*EVENT_RSVP_REOPEN_AFTER_START)
        event.is_rsvp_open = True
    else:
        event.is_rsvp_open = False
    session.commit()
    return RsvpStatusResponse(id=event.id, is_open=event.is_rsvp_open)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        EVENT_NOT_FOUND[0]: {"description": EVENT_NOT_FOUND[1]},
    },
)
def delete_event(
    event_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> None:
    event = _owned_event(session, user, event_id)
    session.delete(event)
    session.commit()


# Separate from `router` above: a guest reaches this by its public token, never by
# the event's id, and signs in to nothing (AC-019). Mounted on its own prefix so its
# path sits beside `/events` rather than under it.
public_router = APIRouter(prefix="/public/events", tags=["Public Events"])


@public_router.get(
    "/{token}",
    responses={
        PUBLIC_EVENT_NOT_FOUND[0]: {"description": PUBLIC_EVENT_NOT_FOUND[1]},
    },
)
def get_public_event(
    token: str,
    session: Annotated[Session, Depends(get_db)],
) -> PublicEventResponse:
    """GET /public/events/{token} (AC-019, AC-020, AC-021): a guest's view of an event.

    Looked up by its public token only, never its id, and open to anyone (no
    sign-in, AC-019). date and time are already kept exactly as the organiser
    entered them in the event's own timezone (never converted to UTC), so they are
    returned verbatim (AC-019). Nothing about RSVPs (counts, names, emails) is ever
    read or exposed here (AC-020, NFR-008). An unknown token gets the same
    not-found message as any other lookup failure (AC-021).
    """
    event = session.scalars(select(Event).where(Event.public_token == token)).first()
    if event is None:
        raise HTTPException(*PUBLIC_EVENT_NOT_FOUND)
    return PublicEventResponse(
        title=event.title,
        description=event.description,
        location=event.location,
        date=event.date,
        time=event.time,
        timezone=event.timezone,
        is_open=event.is_rsvp_open,
    )
