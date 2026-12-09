"""Auto-close RSVPs after start time integration tests (US-013): AC-033.

An event whose start time has already passed cannot be created through the API: POST
/events refuses a start time that is not in the future (AC-011), the same limit already
noted by the US-012 tests (TC-079). Both cases here need an event (and, for TC-094, an
RSVP answered before the event started) whose start time is already in the past relative
to "now", so the organiser and the event/RSVP rows are made directly through `db_session`
with the app's own models, the way the kit's own unit tests do, instead of through the
API that would refuse them. Everything else (the public page, the RSVP submission) is
exercised through the API, exactly as a guest would use it.
"""

import secrets
from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.models import Event, Rsvp


def _organiser(db_session: Session, email: str):
    """A user to own a seeded event, made the same way the conftest signs one in."""
    ensure_user(db_session, email=email, password=secrets.token_urlsafe(16), role=USER_ROLE)
    db_session.commit()
    return find_user(db_session, email)


def _seed_event(db_session: Session, organiser_id: str, **overrides: object) -> Event:
    """An event row with a start time already in the past, made directly: POST /events
    would refuse this same data (AC-011).
    """
    fields: dict[str, object] = {
        "id": str(uuid4()),
        "organiser_id": organiser_id,
        "title": "Past Meetup",
        "description": "A casual catch-up",
        "location": "The Old Town Hall",
        "date": "2026-12-01",
        "time": "09:00",
        "timezone": "Europe/London",
        "capacity": None,
        "public_token": secrets.token_urlsafe(24),
        "is_rsvp_open": True,
    }
    fields.update(overrides)
    event = Event(**fields)
    db_session.add(event)
    db_session.commit()
    return event


def _seed_rsvp(db_session: Session, event_id: str, **overrides: object) -> Rsvp:
    fields: dict[str, object] = {
        "id": str(uuid4()),
        "event_id": event_id,
        "name": "Omar Haddad",
        "email": "omar@example.com",
        "response": "yes",
        "extra_guests": 0,
        "answered_at": datetime(2026, 12, 1, 8, 0, tzinfo=UTC),
    }
    fields.update(overrides)
    rsvp = Rsvp(**fields)
    db_session.add(rsvp)
    db_session.commit()
    return rsvp


def test_tc093_public_page_shows_closed_state_and_refuses_new_rsvp_once_start_time_has_passed(
    client: TestClient, db_session: Session
) -> None:
    organiser = _organiser(db_session, "org100-tc093@example.com")
    event = _seed_event(
        db_session,
        organiser.id,
        title="Past Meetup",
        description="A casual catch-up",
        location="The Old Town Hall",
        date="2026-12-01",
        time="09:00",
        timezone="Europe/London",
    )
    public_token = event.public_token

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    body = public.json()
    assert body["title"] == "Past Meetup"
    assert body["date"] == "2026-12-01"
    assert body["time"] == "09:00"
    assert body["location"] == "The Old Town Hall"
    assert body["description"] == "A casual catch-up"
    assert body["timezone"] == "Europe/London"
    assert body["isOpen"] is False

    rsvp = client.post(
        f"/public/events/{public_token}/rsvp",
        json={"name": "Dana Lee", "email": "dana@example.com", "response": "yes"},
    )
    assert rsvp.status_code not in (200, 201), rsvp.text
    assert "closed" in rsvp.text.lower()

    stored = db_session.query(Rsvp).filter_by(event_id=event.id, email="dana@example.com").first()
    assert stored is None


def test_tc094_existing_guest_cannot_update_their_rsvp_after_the_events_start_time_has_passed(
    client: TestClient, db_session: Session
) -> None:
    organiser = _organiser(db_session, "org100-tc094@example.com")
    event = _seed_event(
        db_session,
        organiser.id,
        title="Past Workshop",
        description="A hands-on session",
        location="The Innovation Centre",
        date="2026-12-02",
        time="10:00",
        timezone="Europe/London",
    )
    _seed_rsvp(
        db_session,
        event.id,
        name="Omar Haddad",
        email="omar@example.com",
        response="yes",
        answered_at=datetime(2026, 12, 1, 8, 0, tzinfo=UTC),
    )
    public_token = event.public_token

    update = client.post(
        f"/public/events/{public_token}/rsvp",
        json={"name": "Omar Haddad", "email": "omar@example.com", "response": "no"},
    )
    assert update.status_code not in (200, 201), update.text
    assert "closed" in update.text.lower()

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    assert public.json()["isOpen"] is False

    stored = db_session.query(Rsvp).filter_by(event_id=event.id, email="omar@example.com").one()
    assert stored.response == "yes"
    assert stored.answered_at == datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
