"""Unit tests for POST /public/events/{token}/rsvp's validation and upsert logic
(US-009).

Exercises the route's logic directly, without going through the HTTP layer (that is
the Test Writer's integration tests).
"""

from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import ORGANISER_ROLE, ensure_user, find_user
from app.errors import (
    PUBLIC_EVENT_NOT_FOUND,
    RSVP_CLOSED,
    RSVP_EVENT_FULL,
    RSVP_EXTRA_GUESTS_INVALID,
    RSVP_INVALID_EMAIL,
    RSVP_NAME_REQUIRED,
)
from app.models import Rsvp
from app.routers.events import create_event, set_rsvp_status, submit_guest_rsvp
from app.schemas import EventCreateRequest, RsvpRequest, RsvpStatusRequest

FUTURE_DATE = "2027-06-15"
FUTURE_TIME = "18:00"
TIMEZONE = "America/New_York"


def _email() -> str:
    return f"unit-rsvp-{uuid4().hex[:12]}@example.com"


def _organiser(db_session: Session):
    email = _email()
    ensure_user(db_session, email=email, password="irrelevant-for-this-test", role=ORGANISER_ROLE)
    db_session.commit()
    user = find_user(db_session, email)
    assert user is not None
    return user


def _event(db_session: Session, **overrides: object):
    owner = _organiser(db_session)
    data: dict[str, object] = {
        "title": "Annual Charity Gala",
        "description": "A night of fundraising and fun",
        "location": "123 Main St, Springfield",
        "date": FUTURE_DATE,
        "time": FUTURE_TIME,
        "timezone": TIMEZONE,
        "capacity": 100,
    }
    data.update(overrides)
    return create_event(EventCreateRequest(**data), owner, db_session), owner


def test_ac023_a_valid_submission_is_recorded_with_an_answer_time(db_session: Session) -> None:
    created, _owner = _event(db_session)

    result = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Alice Nguyen", email="alice.nguyen@example.com", response="yes"),
        db_session,
    )

    assert result.name == "Alice Nguyen"
    assert result.response == "yes"
    assert result.answered_at is not None
    stored = db_session.scalars(select(Rsvp).where(Rsvp.id == result.id)).first()
    assert stored is not None
    assert stored.answered_at == result.answered_at


def test_ac023_submission_against_an_unknown_token_is_not_found(db_session: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            "no-such-token",
            RsvpRequest(name="Alice Nguyen", email="alice.nguyen@example.com", response="yes"),
            db_session,
        )

    assert excinfo.value.status_code == PUBLIC_EVENT_NOT_FOUND[0]


def test_ac023_submission_against_a_closed_event_is_refused(db_session: Session) -> None:
    created, owner = _event(db_session)
    set_rsvp_status(created.id, RsvpStatusRequest(status="closed"), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(name="Oscar Reed", email="oscar.reed@example.com", response="yes"),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_CLOSED[0]
    stored = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).first()
    assert stored is None


def test_ac023_answering_again_with_the_same_email_updates_the_earlier_answer(
    db_session: Session,
) -> None:
    created, _owner = _event(db_session)
    email = "chloe.davis@example.com"

    first = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Chloe Davis", email=email, response="maybe"),
        db_session,
    )
    second = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Chloe Davis", email=email, response="yes", extra_guests=2),
        db_session,
    )

    assert second.id == first.id
    assert second.response == "yes"
    assert second.extra_guests == 2
    count = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert len(count) == 1


def test_ac024_accepts_extra_guests_at_the_bounds_on_a_yes_response(db_session: Session) -> None:
    created, _owner = _event(db_session)

    low = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(
            name="Low Bound", email="low-bound@example.com", response="yes", extra_guests=0
        ),
        db_session,
    )
    high = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(
            name="High Bound", email="high-bound@example.com", response="yes", extra_guests=5
        ),
        db_session,
    )

    assert low.extra_guests == 0
    assert high.extra_guests == 5


def test_ac024_rejects_extra_guests_above_the_maximum(db_session: Session) -> None:
    created, _owner = _event(db_session)

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(
                name="Dan Evans", email="dan.evans@example.com", response="yes", extra_guests=6
            ),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_EXTRA_GUESTS_INVALID[0]


def test_ac024_rejects_a_negative_extra_guests_value(db_session: Session) -> None:
    created, _owner = _event(db_session)

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(
                name="Priya Sharma",
                email="priya.sharma@example.com",
                response="yes",
                extra_guests=-1,
            ),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_EXTRA_GUESTS_INVALID[0]


def test_ac024_rejects_a_non_whole_number_extra_guests_value() -> None:
    with pytest.raises(ValidationError):
        RsvpRequest(
            name="Grace Hunt", email="grace.hunt@example.com", response="yes", extra_guests=2.5
        )


def test_ac024_a_no_response_forces_extra_guests_to_zero(db_session: Session) -> None:
    created, _owner = _event(db_session)

    result = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(
            name="Emma Foster", email="emma.foster@example.com", response="no", extra_guests=3
        ),
        db_session,
    )

    assert result.response == "no"
    assert result.extra_guests == 0


def test_ac024_a_maybe_response_forces_extra_guests_to_zero(db_session: Session) -> None:
    created, _owner = _event(db_session)

    result = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(
            name="Felix Grant", email="felix.grant@example.com", response="maybe", extra_guests=4
        ),
        db_session,
    )

    assert result.response == "maybe"
    assert result.extra_guests == 0


def test_ac025_rejects_a_blank_name(db_session: Session) -> None:
    created, _owner = _event(db_session)

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(name="   ", email="ian.jones@example.com", response="yes"),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_NAME_REQUIRED[0]


def test_ac025_rejects_an_invalid_email_format(db_session: Session) -> None:
    created, _owner = _event(db_session)

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(name="Jane King", email="not-an-email", response="yes"),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_INVALID_EMAIL[0]


def test_ac025_rejects_a_missing_response() -> None:
    with pytest.raises(ValidationError):
        RsvpRequest(name="Kevin Lee", email="kevin.lee@example.com")


def test_ac026_resubmitting_with_the_same_email_updates_name_response_and_extras(
    db_session: Session,
) -> None:
    created, _owner = _event(db_session)
    email = "alice.wong@example.com"

    first = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Alice Wong", email=email, response="yes", extra_guests=2),
        db_session,
    )
    second = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Alice W.", email=email, response="maybe", extra_guests=0),
        db_session,
    )

    assert second.id == first.id
    assert second.name == "Alice W."
    assert second.response == "maybe"
    assert second.extra_guests == 0
    rows = db_session.scalars(
        select(Rsvp).where(Rsvp.event_id == created.id, Rsvp.email == email)
    ).all()
    assert len(rows) == 1


def test_ac027_a_previously_unused_email_creates_a_separate_entry(
    db_session: Session,
) -> None:
    created, _owner = _event(db_session)

    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Alice Wong", email="alice@example.com", response="yes", extra_guests=2),
        db_session,
    )
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Bob Lee", email="bob@example.com", response="yes", extra_guests=1),
        db_session,
    )

    rows = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert len(rows) == 2
    emails = {row.email for row in rows}
    assert emails == {"alice@example.com", "bob@example.com"}


def test_ac028_a_new_yes_is_refused_once_capacity_is_reached(db_session: Session) -> None:
    created, _owner = _event(db_session, capacity=3)
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Alice", email="alice@example.com", response="yes", extra_guests=0),
        db_session,
    )
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Bob", email="bob@example.com", response="yes", extra_guests=1),
        db_session,
    )

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(
                name="Charlie", email="charlie@example.com", response="yes", extra_guests=0
            ),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_EVENT_FULL[0]
    rows = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert len(rows) == 2


def test_ac028_increasing_extras_beyond_remaining_space_is_refused(db_session: Session) -> None:
    created, _owner = _event(db_session, capacity=5)
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Dana", email="dana@example.com", response="yes", extra_guests=1),
        db_session,
    )
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Eli", email="eli@example.com", response="yes", extra_guests=1),
        db_session,
    )

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(name="Dana", email="dana@example.com", response="yes", extra_guests=3),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_EVENT_FULL[0]
    stored = db_session.scalars(
        select(Rsvp).where(Rsvp.event_id == created.id, Rsvp.email == "dana@example.com")
    ).first()
    assert stored is not None
    assert stored.extra_guests == 1


def test_ac028_re_submitting_the_same_yes_at_capacity_is_not_refused(db_session: Session) -> None:
    created, _owner = _event(db_session, capacity=1)
    first = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Fay", email="fay@example.com", response="yes", extra_guests=0),
        db_session,
    )

    second = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Fay Gray", email="fay@example.com", response="yes", extra_guests=0),
        db_session,
    )

    assert second.id == first.id
    assert second.name == "Fay Gray"


def test_ac029_a_no_is_still_accepted_once_capacity_is_reached(db_session: Session) -> None:
    created, _owner = _event(db_session, capacity=1)
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Ivy", email="ivy@example.com", response="yes", extra_guests=0),
        db_session,
    )

    result = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Kim", email="kim@example.com", response="no"),
        db_session,
    )

    assert result.response == "no"


def test_ac029_a_maybe_is_still_accepted_once_capacity_is_reached(db_session: Session) -> None:
    created, _owner = _event(db_session, capacity=1)
    submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Nina", email="nina@example.com", response="yes", extra_guests=0),
        db_session,
    )

    result = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Pia", email="pia@example.com", response="maybe"),
        db_session,
    )

    assert result.response == "maybe"


def test_ac030_a_yes_is_never_refused_when_the_event_has_no_capacity(
    db_session: Session,
) -> None:
    created, _owner = _event(db_session, capacity=None)
    for i in range(50):
        submit_guest_rsvp(
            created.public_token,
            RsvpRequest(name=f"Guest {i}", email=f"guest{i}@example.com", response="yes"),
            db_session,
        )

    result = submit_guest_rsvp(
        created.public_token,
        RsvpRequest(name="Liam", email="liam@example.com", response="yes", extra_guests=5),
        db_session,
    )

    assert result.response == "yes"
    assert result.extra_guests == 5
