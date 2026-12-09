"""Pydantic request and response models.

One pair per entity in the approved data model, plus the placeholder every
generated route returns until it has been implemented. Every model is an ApiModel,
so its JSON uses camelCase names (app/api_model.py).
"""

from datetime import datetime
from typing import Literal

from app.api_model import ApiModel


class StubResponse(ApiModel):
    """What a generated route returns until someone implements it.

    A stub that returns a typed body rather than raising keeps the service
    startable and its OpenAPI document complete, so the frontend can be built
    against the agreed shape while the handlers are still being written.
    """

    endpoint: str
    status: str = "not_implemented"
    detail: str = "Scaffolded from the approved API spec; no behaviour yet."


class UserCreate(ApiModel):
    email: str
    role: str


class UserRead(ApiModel):
    id: str
    email: str
    role: str


class SignupRequest(ApiModel):
    """What POST /auth/signup takes: an email and a plain password to hash (AC-001)."""

    email: str
    password: str


class SignupResponse(ApiModel):
    """What POST /auth/signup returns: the new organiser's id and a working session
    token, never the password or its hash (AC-001, NFR-004).
    """

    id: str
    token: str


class SignInRequest(ApiModel):
    """What POST /auth/signin takes: an email and a password to check (AC-004, AC-005)."""

    email: str
    password: str


class SignInResponse(ApiModel):
    """What POST /auth/signin returns: an opaque session token (AC-004)."""

    token: str


class SignOutResponse(ApiModel):
    """What POST /auth/signout returns: confirmation that the session is revoked (AC-006)."""

    revoked: bool


class EventCreateRequest(ApiModel):
    """What POST /events takes: an event's key details (AC-009, AC-010, AC-011).

    Lengths, the capacity range and the future-start check are refused with a clear,
    field-naming message by the route's logic, not by field constraints here, so every
    refusal can share one message shape with the rest of the API (NFR-003).
    """

    title: str
    description: str | None = None
    location: str
    # Split into date, time and timezone (not one combined timestamp) because the
    # organiser's "future" is judged in their chosen per-event timezone (AC-009), and the
    # frontend's date/time inputs are themselves separate fields.
    date: str
    time: str
    timezone: str
    capacity: int | None = None


class EventUpdateRequest(ApiModel):
    """What PATCH /events/{id} takes: any subset of an event's fields to change
    (AC-012). Every field is optional here (unlike EventCreateRequest): only the
    fields the organiser actually sends are changed, everything else on the event
    stays as it was. The same validation rules as creation apply to any field sent.
    """

    title: str | None = None
    description: str | None = None
    location: str | None = None
    date: str | None = None
    time: str | None = None
    timezone: str | None = None
    capacity: int | None = None


class EventResponse(ApiModel):
    """What POST /events returns: the stored event and its unique, hard-to-guess public
    link (AC-009, NFR-007).
    """

    id: str
    title: str
    description: str | None = None
    location: str
    date: str
    time: str
    timezone: str
    capacity: int | None = None
    public_token: str


class PublicEventResponse(ApiModel):
    """What GET /public/events/{token} returns: everything a guest needs to read the
    event and decide whether to RSVP, with the date and time shown in the event's own
    timezone (AC-019) and nothing about who else has responded (AC-020).
    """

    title: str
    description: str | None = None
    location: str
    date: str
    time: str
    timezone: str
    # Whether the organiser is still accepting RSVPs (FR-8): guests see this instead
    # of any count, so the page can explain a closed event without naming anyone.
    is_open: bool


class RsvpStatusRequest(ApiModel):
    """What PATCH /events/{id}/rsvp-status takes: the RSVP state the organiser wants
    the event to be in (AC-031, AC-032).
    """

    status: Literal["open", "closed"]


class RsvpStatusResponse(ApiModel):
    """What PATCH /events/{id}/rsvp-status returns: the event and whether it now
    accepts RSVPs (AC-031, AC-032), the same flag the public page reads (AC-020's
    sibling `is_open` on PublicEventResponse).
    """

    id: str
    is_open: bool


class RsvpRequest(ApiModel):
    """What POST /public/events/{token}/rsvp takes: a guest's name, email and answer
    (AC-023), with an extra-guests count that only matters for a Yes answer (AC-024).

    Name and response are required here (missing either is refused by this model
    itself, with FastAPI's own clear, field-naming message, NFR-003). The email
    format, the 0-5 extra-guests range and the "forced to 0 unless Yes" rule are
    checked by the route's logic instead, so their refusals can share one message
    shape with the rest of the API (the same convention as EventCreateRequest).
    """

    name: str
    email: str
    response: Literal["yes", "no", "maybe"]
    extra_guests: int = 0


class RsvpResponse(ApiModel):
    """What POST /public/events/{token}/rsvp returns: the stored RSVP, its extra
    guests as actually recorded (0 unless the response is Yes, AC-024), and the time
    the answer was recorded (AC-023).
    """

    id: str
    name: str
    email: str
    response: Literal["yes", "no", "maybe"]
    extra_guests: int
    answered_at: datetime


class GuestRsvp(ApiModel):
    """One guest list entry: what GET /events/{id}/rsvps returns, one per RSVP
    (AC-034), with the guest's name and email never exposed to any organiser but the
    event's own (AC-036, NFR-008).
    """

    id: str
    name: str
    email: str
    response: Literal["yes", "no", "maybe"]
    extra_guests: int
    answered_at: datetime


class GuestListResponse(ApiModel):
    """What GET /events/{id}/rsvps returns: the matching guests (AC-034, AC-035) and
    the total headcount of Yes answers plus their extra guests, counted across every
    guest regardless of any response filter applied (AC-034).
    """

    guests: list[GuestRsvp]
    headcount: int


class EventSummary(ApiModel):
    """One entry of GET /events: an owned event's date, title and its Yes/No/Maybe
    response counts (AC-017), listed upcoming first then past (AC-018 keeps this to
    only the signed-in organiser's own events).
    """

    id: str
    title: str
    date: str
    time: str
    timezone: str
    yes_count: int
    no_count: int
    maybe_count: int
