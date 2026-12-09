"""Event creation (US-004).

POST /events validates the submitted details (lengths, capacity range, a start that is
still in the future in the event's own timezone) and assigns the new event a unique,
hard-to-guess public link (AC-009, AC-010, AC-011, NFR-007).
"""

import csv
import io
import re
import secrets
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_model import ApiModel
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
    GUEST_LIST_RESPONSE_FILTER_INVALID,
    PUBLIC_EVENT_NOT_FOUND,
    RSVP_CLOSED,
    RSVP_EVENT_FULL,
    RSVP_EXTRA_GUESTS_INVALID,
    RSVP_INVALID_EMAIL,
    RSVP_NAME_REQUIRED,
)
from app.models import Event, Rsvp, User
from app.schemas import (
    EventCreateRequest,
    EventResponse,
    EventSummary,
    EventUpdateRequest,
    GuestListResponse,
    GuestRsvp,
    PublicEventResponse,
    RsvpRequest,
    RsvpResponse,
    RsvpStatusRequest,
    RsvpStatusResponse,
)

# POST /public/events/{token}/rsvps (US-006's sibling guest-list stories, referenced by
# the US-005/US-006/US-008/US-012 tests but not yet in the excerpt of the API spec this
# ticket was given): closed RSVPs refuse a new or updated answer (AC-031).
RSVPS_CLOSED = (
    status.HTTP_409_CONFLICT,
    "RSVPs are closed for this event.",
)


class RsvpSubmitRequest(ApiModel):
    """What POST /public/events/{token}/rsvps takes: a guest's answer."""

    name: str
    email: str
    response: Literal["yes", "no", "maybe"]
    extra_guests: int = 0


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
# Same shape as auth's own check (AC-025): a plausible "local@domain.tld" address,
# no whitespace. Rejecting a real address nobody uses beats accepting "not-an-email".
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RSVP_EXTRA_GUESTS_MIN = 0
RSVP_EXTRA_GUESTS_MAX = 5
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


def event_accepts_rsvps(event: Event) -> bool:
    """Whether RSVPs are currently open for this event (AC-033): the organiser's own
    `is_rsvp_open` toggle (US-012) is not enough on its own, because an event auto-closes
    the moment its start time, read in its own timezone, has passed, with no manual
    action needed from the organiser.
    """
    return event.is_rsvp_open and event_starts_in_the_future(event.date, event.time, event.timezone)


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


@router.get(
    "/{event_id}/rsvps",
    responses={
        EVENT_NOT_FOUND[0]: {"description": EVENT_NOT_FOUND[1]},
        GUEST_LIST_RESPONSE_FILTER_INVALID[0]: {
            "description": GUEST_LIST_RESPONSE_FILTER_INVALID[1]
        },
    },
)
def list_rsvps(
    event_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
    response: str | None = None,
) -> GuestListResponse:
    """The guest list of the caller's own event: never another organiser's (AC-036,
    NFR-008, NFR-009), scoped the same way every other `/events/{id}` route is
    (`_owned_event`), with name and email exposed only here. Filtering by response
    (AC-035) narrows the guests shown but never the headcount, which always counts
    every Yes answer plus its extra guests (AC-034).

    `response` is read as a plain string, not the Literal the stored value is (so an
    unrecognised value is refused with a clear 400, AC-035/TC-109, rather than
    FastAPI's generic 422), and matched case-insensitively since guests' responses
    are stored lowercase but the filter is written Yes/No/Maybe.
    """
    event = _owned_event(session, user, event_id)
    normalized = response.lower() if response is not None else None
    if normalized is not None and normalized not in ("yes", "no", "maybe"):
        raise HTTPException(*GUEST_LIST_RESPONSE_FILTER_INVALID)
    guests = sorted(
        (rsvp for rsvp in event.rsvps if normalized is None or rsvp.response == normalized),
        key=lambda rsvp: rsvp.answered_at,
    )
    headcount = sum(rsvp.extra_guests + 1 for rsvp in event.rsvps if rsvp.response == "yes")
    return GuestListResponse(
        guests=[GuestRsvp.model_validate(rsvp) for rsvp in guests],
        headcount=headcount,
    )


@router.get(
    "/{event_id}/rsvps.csv",
    responses={
        EVENT_NOT_FOUND[0]: {"description": EVENT_NOT_FOUND[1]},
    },
)
def export_rsvps_csv(
    event_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> PlainTextResponse:
    """The guest list of the caller's own event as a CSV download: scoped the same way
    `list_rsvps` is, so another organiser's guest list is never disclosed (AC-018).
    """
    event = _owned_event(session, user, event_id)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["name", "email", "response", "extra_guests", "answered_at"])
    for rsvp in sorted(event.rsvps, key=lambda rsvp: rsvp.answered_at):
        writer.writerow(
            [rsvp.name, rsvp.email, rsvp.response, rsvp.extra_guests, rsvp.answered_at.isoformat()]
        )
    return PlainTextResponse(buffer.getvalue(), media_type="text/csv")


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
        is_open=event_accepts_rsvps(event),
    )


@public_router.post(
    "/{token}/rsvps",
    status_code=status.HTTP_201_CREATED,
    responses={
        PUBLIC_EVENT_NOT_FOUND[0]: {"description": PUBLIC_EVENT_NOT_FOUND[1]},
        RSVPS_CLOSED[0]: {"description": RSVPS_CLOSED[1]},
    },
)
def submit_rsvp(
    token: str,
    body: RsvpSubmitRequest,
    session: Annotated[Session, Depends(get_db)],
) -> GuestRsvp:
    """A guest's answer to an event's public invite, looked up by its public token
    only (AC-019's sibling guest-submission story). Answering again with the same
    email updates the earlier answer instead of adding a second one (FR-6). Refused
    once the organiser has closed RSVPs (AC-031): neither a new nor an updated
    answer is accepted while closed.
    """
    event = session.scalars(select(Event).where(Event.public_token == token)).first()
    if event is None:
        raise HTTPException(*PUBLIC_EVENT_NOT_FOUND)
    if not event_accepts_rsvps(event):
        raise HTTPException(*RSVPS_CLOSED)
    existing = session.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id, Rsvp.email == body.email)
    ).first()
    answered_at = datetime.now(UTC)
    if existing is not None:
        existing.name = body.name
        existing.response = body.response
        existing.extra_guests = body.extra_guests
        existing.answered_at = answered_at
        rsvp = existing
    else:
        rsvp = Rsvp(
            id=str(uuid4()),
            event_id=event.id,
            name=body.name,
            email=body.email,
            response=body.response,
            extra_guests=body.extra_guests,
            answered_at=answered_at,
        )
        session.add(rsvp)
    session.commit()
    return GuestRsvp.model_validate(rsvp)


def _validate_rsvp_fields(body: RsvpRequest) -> int:
    """Raises the field-specific error (AC-025, AC-024) the submitted fields fail,
    if any, and returns the extra guests count as actually recorded: 0 unless the
    response is Yes (AC-024), whatever value was submitted for No or Maybe.
    """
    if not body.name.strip():
        raise HTTPException(*RSVP_NAME_REQUIRED)
    if not _EMAIL_RE.match(body.email):
        raise HTTPException(*RSVP_INVALID_EMAIL)
    if body.response != "yes":
        return 0
    if not (RSVP_EXTRA_GUESTS_MIN <= body.extra_guests <= RSVP_EXTRA_GUESTS_MAX):
        raise HTTPException(*RSVP_EXTRA_GUESTS_INVALID)
    return body.extra_guests


def _check_capacity(
    session: Session, event: Event, extra_guests: int, existing: Rsvp | None
) -> None:
    """Raises RSVP_EVENT_FULL (AC-028) when this Yes would push the event's Yes
    headcount (Yes answers plus their extra guests) past its capacity. The guest's
    own prior headcount, if they already have a Yes answer, is excluded from the
    current total so re-submitting the same numbers is never refused (AC-029's
    sibling: capacity never blocks No/Maybe, and never blocks staying the same).
    """
    rsvps = session.scalars(select(Rsvp).where(Rsvp.event_id == event.id)).all()
    current_total = sum(
        1 + r.extra_guests
        for r in rsvps
        if r.response == "yes" and (existing is None or r.id != existing.id)
    )
    if current_total + 1 + extra_guests > event.capacity:
        raise HTTPException(*RSVP_EVENT_FULL)


@public_router.post(
    "/{token}/rsvp",
    status_code=status.HTTP_201_CREATED,
    responses={
        PUBLIC_EVENT_NOT_FOUND[0]: {"description": PUBLIC_EVENT_NOT_FOUND[1]},
        RSVP_NAME_REQUIRED[0]: {"description": RSVP_NAME_REQUIRED[1]},
        RSVP_INVALID_EMAIL[0]: {"description": RSVP_INVALID_EMAIL[1]},
        RSVP_EXTRA_GUESTS_INVALID[0]: {"description": RSVP_EXTRA_GUESTS_INVALID[1]},
        RSVP_CLOSED[0]: {"description": RSVP_CLOSED[1]},
        RSVP_EVENT_FULL[0]: {"description": RSVP_EVENT_FULL[1]},
    },
)
def submit_guest_rsvp(
    token: str,
    body: RsvpRequest,
    session: Annotated[Session, Depends(get_db)],
) -> RsvpResponse:
    """Submit or update a guest's RSVP by email (US-009, AC-023, AC-024, AC-025).

    Looked up by the event's public token only, never its id (same as every other
    public route). Answering again with the same email updates the earlier answer
    instead of adding a second one, stamping a fresh answer time either way
    (AC-023). Refused once the event is closed to RSVPs (AC-031/AC-033's
    `is_rsvp_open` flag): neither a new nor an updated answer is accepted while
    closed.
    """
    event = session.scalars(select(Event).where(Event.public_token == token)).first()
    if event is None:
        raise HTTPException(*PUBLIC_EVENT_NOT_FOUND)
    if not event_accepts_rsvps(event):
        raise HTTPException(*RSVP_CLOSED)
    extra_guests = _validate_rsvp_fields(body)
    name = body.name.strip()
    answered_at = datetime.now(UTC)
    existing = session.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id, Rsvp.email == body.email)
    ).first()
    if body.response == "yes" and event.capacity is not None:
        _check_capacity(session, event, extra_guests, existing)
    if existing is not None:
        existing.name = name
        existing.response = body.response
        existing.extra_guests = extra_guests
        existing.answered_at = answered_at
        rsvp = existing
    else:
        rsvp = Rsvp(
            id=str(uuid4()),
            event_id=event.id,
            name=name,
            email=body.email,
            response=body.response,
            extra_guests=extra_guests,
            answered_at=answered_at,
        )
        session.add(rsvp)
    session.commit()
    return RsvpResponse(
        id=rsvp.id,
        name=rsvp.name,
        email=rsvp.email,
        response=rsvp.response,
        extra_guests=rsvp.extra_guests,
        answered_at=rsvp.answered_at,
    )
