"""Unit tests for POST /events's validation and creation logic (US-004).

Exercises the route's validation helpers and database logic directly, without going
through the HTTP layer (that is the Test Writer's integration tests).
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import ORGANISER_ROLE, ensure_user, find_user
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
)
from app.models import Event, Rsvp
from app.routers.events import (
    create_event,
    delete_event,
    event_accepts_rsvps,
    event_starts_in_the_future,
    export_rsvps_csv,
    get_event,
    get_public_event,
    list_events,
    list_rsvps,
    set_rsvp_status,
    submit_guest_rsvp,
    update_event,
    validate_event_fields,
)
from app.schemas import (
    EventCreateRequest,
    EventUpdateRequest,
    RsvpRequest,
    RsvpStatusRequest,
)

PAST_DATE = "2020-01-10"
PAST_TIME = "10:00"

FUTURE_DATE = "2027-06-15"
FUTURE_TIME = "18:00"
TIMEZONE = "America/New_York"


def _email() -> str:
    return f"unit-events-{uuid4().hex[:12]}@example.com"


def _organiser(db_session: Session):
    email = _email()
    ensure_user(db_session, email=email, password="irrelevant-for-this-test", role=ORGANISER_ROLE)
    db_session.commit()
    user = find_user(db_session, email)
    assert user is not None
    return user


def _valid_request(**overrides: object) -> EventCreateRequest:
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
    return EventCreateRequest(**data)


def test_ac009_a_future_start_in_the_event_timezone_is_accepted() -> None:
    assert event_starts_in_the_future(FUTURE_DATE, FUTURE_TIME, TIMEZONE) is True


def test_ac011_rejects_a_start_time_in_the_past() -> None:
    past = (datetime.now(UTC) - timedelta(days=1)).strftime("%Y-%m-%d")
    assert event_starts_in_the_future(past, "10:00", TIMEZONE) is False


def test_ac009_a_different_timezone_can_flip_whether_the_same_clock_time_is_future() -> None:
    # A date/time that is already past in UTC can still be in the future read in a
    # timezone far enough west (AC-009): the check must use the event's own timezone.
    soon = datetime.now(UTC) + timedelta(hours=1)
    date, time = soon.strftime("%Y-%m-%d"), soon.strftime("%H:%M")
    assert event_starts_in_the_future(date, time, "Etc/GMT+12") is True


def test_ac011_an_unparsable_date_time_or_timezone_is_never_in_the_future() -> None:
    assert event_starts_in_the_future("not-a-date", FUTURE_TIME, TIMEZONE) is False
    assert event_starts_in_the_future(FUTURE_DATE, FUTURE_TIME, "Not/A_Zone") is False


def test_ac001_valid_fields_pass_validation() -> None:
    validate_event_fields(_valid_request())


def test_ac011_rejects_a_title_longer_than_120_characters() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_event_fields(_valid_request(title="A" * 121))

    assert excinfo.value.status_code == EVENT_TITLE_TOO_LONG[0]


def test_ac011_rejects_a_description_longer_than_2000_characters() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_event_fields(_valid_request(description="B" * 2001))

    assert excinfo.value.status_code == EVENT_DESCRIPTION_TOO_LONG[0]


def test_ac011_rejects_a_location_longer_than_200_characters() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_event_fields(_valid_request(location="C" * 201))

    assert excinfo.value.status_code == EVENT_LOCATION_TOO_LONG[0]


def test_ac010_accepts_a_whole_number_capacity_at_the_bounds() -> None:
    validate_event_fields(_valid_request(capacity=1))
    validate_event_fields(_valid_request(capacity=1000))


def test_ac010_rejects_a_capacity_below_the_minimum() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_event_fields(_valid_request(capacity=0))

    assert excinfo.value.status_code == EVENT_CAPACITY_INVALID[0]


def test_ac010_rejects_a_capacity_above_the_maximum() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_event_fields(_valid_request(capacity=1001))

    assert excinfo.value.status_code == EVENT_CAPACITY_INVALID[0]


def test_ac011_an_empty_capacity_is_accepted_as_unlimited() -> None:
    validate_event_fields(_valid_request(capacity=None))


def test_ac009_creating_an_event_assigns_a_public_link(db_session: Session) -> None:
    organiser = _organiser(db_session)

    result = create_event(_valid_request(), organiser, db_session)

    assert result.public_token
    assert result.title == "Annual Charity Gala"
    assert result.capacity == 100


def test_ac009_two_events_with_identical_details_get_different_public_links(
    db_session: Session,
) -> None:
    organiser = _organiser(db_session)

    first = create_event(_valid_request(title="Book Club Meeting"), organiser, db_session)
    second = create_event(_valid_request(title="Book Club Meeting"), organiser, db_session)

    assert first.public_token != second.public_token


def test_ac011_creating_an_event_with_a_past_start_is_refused(db_session: Session) -> None:
    organiser = _organiser(db_session)

    with pytest.raises(HTTPException) as excinfo:
        create_event(_valid_request(date="2020-01-01", time="10:00"), organiser, db_session)

    assert excinfo.value.status_code == EVENT_START_IN_PAST[0]


def test_ac012_edits_to_an_owned_event_are_saved(db_session: Session) -> None:
    organiser = _organiser(db_session)
    created = create_event(_valid_request(), organiser, db_session)

    updated = update_event(
        created.id,
        EventUpdateRequest(title="Updated Title", capacity=200),
        organiser,
        db_session,
    )

    assert updated.title == "Updated Title"
    assert updated.capacity == 200
    # Fields not sent keep their original values.
    assert updated.location == "123 Main St, Springfield"


def test_ac012_rejects_an_out_of_range_capacity_and_keeps_the_original(
    db_session: Session,
) -> None:
    organiser = _organiser(db_session)
    created = create_event(_valid_request(capacity=50), organiser, db_session)

    with pytest.raises(HTTPException) as excinfo:
        update_event(created.id, EventUpdateRequest(capacity=0), organiser, db_session)

    assert excinfo.value.status_code == EVENT_CAPACITY_INVALID[0]
    unchanged = get_event(created.id, organiser, db_session)
    assert unchanged.capacity == 50


def test_ac012_rejects_a_title_longer_than_120_characters_on_edit(db_session: Session) -> None:
    organiser = _organiser(db_session)
    created = create_event(_valid_request(), organiser, db_session)

    with pytest.raises(HTTPException) as excinfo:
        update_event(created.id, EventUpdateRequest(title="A" * 121), organiser, db_session)

    assert excinfo.value.status_code == EVENT_TITLE_TOO_LONG[0]


def test_ac012_rejects_a_past_start_time_on_edit(db_session: Session) -> None:
    organiser = _organiser(db_session)
    created = create_event(_valid_request(), organiser, db_session)

    with pytest.raises(HTTPException) as excinfo:
        update_event(
            created.id,
            EventUpdateRequest(date="2020-01-01", time="10:00"),
            organiser,
            db_session,
        )

    assert excinfo.value.status_code == EVENT_START_IN_PAST[0]


def test_ac013_viewing_another_organisers_event_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        get_event(created.id, stranger, db_session)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]


def test_ac013_editing_another_organisers_event_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        update_event(created.id, EventUpdateRequest(title="Hacked Title"), stranger, db_session)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
    unchanged = get_event(created.id, owner, db_session)
    assert unchanged.title == "Annual Charity Gala"


def test_ac015_deleting_an_event_removes_it_and_its_public_link(db_session: Session) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    public_token = created.public_token

    delete_event(created.id, owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        get_event(created.id, owner, db_session)
    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
    assert db_session.query(Rsvp).filter_by(event_id=created.id).first() is None
    assert db_session.query(Event).filter_by(public_token=public_token).first() is None


def test_ac015_deleting_an_event_cascades_to_its_rsvps(db_session: Session) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    db_session.add(
        Rsvp(
            id=str(uuid4()),
            event_id=created.id,
            name="Maria",
            email="maria@example.com",
            response="yes",
            extra_guests=0,
            answered_at=datetime.now(UTC),
        )
    )
    db_session.commit()

    delete_event(created.id, owner, db_session)
    db_session.commit()

    assert db_session.query(Rsvp).filter_by(event_id=created.id).count() == 0


def test_ac015_deleting_an_already_deleted_event_is_not_found(db_session: Session) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    delete_event(created.id, owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        delete_event(created.id, owner, db_session)
    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]


def test_ac016_deleting_another_organisers_event_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        delete_event(created.id, stranger, db_session)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
    unchanged = get_event(created.id, owner, db_session)
    assert unchanged.title == "Annual Charity Gala"


def _add_rsvps(db_session: Session, event_id: str, **counts: int) -> None:
    for response, count in counts.items():
        for _ in range(count):
            db_session.add(
                Rsvp(
                    id=str(uuid4()),
                    event_id=event_id,
                    name="Guest",
                    email="guest@example.com",
                    response=response,
                    extra_guests=0,
                    answered_at=datetime.now(UTC),
                )
            )
    db_session.commit()


def test_ac017_lists_only_the_callers_events_upcoming_first_then_past(
    db_session: Session,
) -> None:
    organiser = _organiser(db_session)
    past = Event(
        id=str(uuid4()),
        organiser_id=organiser.id,
        title="Past Picnic",
        description=None,
        location="Park",
        date="2020-01-10",
        time="10:00",
        timezone=TIMEZONE,
        capacity=None,
        public_token=str(uuid4()),
    )
    db_session.add(past)
    db_session.commit()
    soon = create_event(
        _valid_request(title="Spring Gala", date="2027-03-15", time="18:00"),
        organiser,
        db_session,
    )
    create_event(
        _valid_request(title="Summer BBQ", date="2027-06-01", time="12:00"),
        organiser,
        db_session,
    )
    _add_rsvps(db_session, past.id, yes=5, no=2, maybe=1)
    _add_rsvps(db_session, soon.id, yes=3, no=1, maybe=2)

    results = list_events(organiser, db_session)

    assert [event.title for event in results] == ["Spring Gala", "Summer BBQ", "Past Picnic"]
    by_title = {event.title: event for event in results}
    assert (by_title["Spring Gala"].yes_count, by_title["Spring Gala"].no_count) == (3, 1)
    assert by_title["Spring Gala"].maybe_count == 2
    assert (by_title["Summer BBQ"].yes_count, by_title["Summer BBQ"].no_count) == (0, 0)
    assert by_title["Summer BBQ"].maybe_count == 0
    assert (by_title["Past Picnic"].yes_count, by_title["Past Picnic"].no_count) == (5, 2)
    assert by_title["Past Picnic"].maybe_count == 1


def test_ac017_an_organiser_with_no_events_gets_an_empty_list(db_session: Session) -> None:
    organiser = _organiser(db_session)

    assert list_events(organiser, db_session) == []


def test_ac018_another_organisers_events_never_appear(db_session: Session) -> None:
    mine = _organiser(db_session)
    other = _organiser(db_session)
    create_event(_valid_request(title="Mine"), mine, db_session)
    create_event(_valid_request(title="Theirs"), other, db_session)

    results = list_events(mine, db_session)

    assert [event.title for event in results] == ["Mine"]


def test_ac019_public_lookup_returns_the_full_event_in_its_own_timezone(
    db_session: Session,
) -> None:
    organiser = _organiser(db_session)
    created = create_event(_valid_request(title="Annual Tea Party"), organiser, db_session)

    public = get_public_event(created.public_token, db_session)

    assert public.title == "Annual Tea Party"
    assert public.date == FUTURE_DATE
    assert public.time == FUTURE_TIME
    assert public.timezone == TIMEZONE
    assert public.location == "123 Main St, Springfield"
    assert public.description == "A night of fundraising and fun"


def test_ac020_public_lookup_never_includes_attendee_data(db_session: Session) -> None:
    organiser = _organiser(db_session)
    created = create_event(_valid_request(), organiser, db_session)
    db_session.add(
        Rsvp(
            id=str(uuid4()),
            event_id=created.id,
            name="Maria",
            email="maria@example.com",
            response="yes",
            extra_guests=0,
            answered_at=datetime.now(UTC),
        )
    )
    db_session.commit()

    public = get_public_event(created.public_token, db_session)

    body = public.model_dump()
    assert "Maria" not in str(body)
    assert "maria@example.com" not in str(body)
    assert not hasattr(public, "yes_count")
    assert not hasattr(public, "attendee_count")


def test_ac021_public_lookup_of_an_unknown_token_is_refused(db_session: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        get_public_event("no-such-token", db_session)

    assert excinfo.value.status_code == PUBLIC_EVENT_NOT_FOUND[0]


def test_ac031_closing_an_open_event_marks_it_closed(db_session: Session) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    result = set_rsvp_status(created.id, RsvpStatusRequest(status="closed"), owner, db_session)

    assert result.is_open is False
    public = get_public_event(created.public_token, db_session)
    assert public.is_open is False


def test_ac031_closing_another_organisers_event_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        set_rsvp_status(created.id, RsvpStatusRequest(status="closed"), stranger, db_session)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
    public = get_public_event(created.public_token, db_session)
    assert public.is_open is True


def test_ac032_reopening_a_future_closed_event_lets_guests_answer_again(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    set_rsvp_status(created.id, RsvpStatusRequest(status="closed"), owner, db_session)

    result = set_rsvp_status(created.id, RsvpStatusRequest(status="open"), owner, db_session)

    assert result.is_open is True
    public = get_public_event(created.public_token, db_session)
    assert public.is_open is True


def test_ac032_reopening_is_refused_once_the_start_time_has_passed(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    past = Event(
        id=str(uuid4()),
        organiser_id=owner.id,
        title="Already Happened",
        description=None,
        location="Park",
        date="2020-01-10",
        time="10:00",
        timezone=TIMEZONE,
        capacity=None,
        public_token=str(uuid4()),
        is_rsvp_open=False,
    )
    db_session.add(past)
    db_session.commit()

    with pytest.raises(HTTPException) as excinfo:
        set_rsvp_status(past.id, RsvpStatusRequest(status="open"), owner, db_session)

    assert excinfo.value.status_code == EVENT_RSVP_REOPEN_AFTER_START[0]
    public = get_public_event(past.public_token, db_session)
    assert public.is_open is False


def test_ac032_reopening_another_organisers_event_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    set_rsvp_status(created.id, RsvpStatusRequest(status="closed"), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        set_rsvp_status(created.id, RsvpStatusRequest(status="open"), stranger, db_session)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
    public = get_public_event(created.public_token, db_session)
    assert public.is_open is False


def _past_event(db_session: Session, owner, **overrides: object) -> Event:
    data: dict[str, object] = {
        "id": str(uuid4()),
        "organiser_id": owner.id,
        "title": "Past Meetup",
        "description": None,
        "location": "Park",
        "date": PAST_DATE,
        "time": PAST_TIME,
        "timezone": TIMEZONE,
        "capacity": None,
        "public_token": str(uuid4()),
        "is_rsvp_open": True,
    }
    data.update(overrides)
    event = Event(**data)
    db_session.add(event)
    db_session.commit()
    return event


def test_ac033_an_unclosed_event_past_its_start_time_reports_as_closed(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    past = _past_event(db_session, owner)

    assert event_accepts_rsvps(past) is False
    public = get_public_event(past.public_token, db_session)
    assert public.is_open is False


def test_ac033_a_future_event_that_was_never_closed_still_accepts_rsvps(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    event = db_session.get(Event, created.id)

    assert event_accepts_rsvps(event) is True
    public = get_public_event(created.public_token, db_session)
    assert public.is_open is True


def test_ac033_submitting_an_rsvp_once_the_start_time_has_passed_is_refused(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    past = _past_event(db_session, owner)

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            past.public_token,
            RsvpRequest(name="Dana Lee", email="dana@example.com", response="yes"),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_CLOSED[0]
    assert db_session.query(Rsvp).filter_by(event_id=past.id).first() is None


def test_ac033_an_existing_guest_cannot_update_their_answer_after_start_time(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    past = _past_event(db_session, owner)
    db_session.add(
        Rsvp(
            id=str(uuid4()),
            event_id=past.id,
            name="Omar Haddad",
            email="omar@example.com",
            response="yes",
            extra_guests=0,
            answered_at=datetime.now(UTC),
        )
    )
    db_session.commit()

    with pytest.raises(HTTPException) as excinfo:
        submit_guest_rsvp(
            past.public_token,
            RsvpRequest(name="Omar Haddad", email="omar@example.com", response="no"),
            db_session,
        )

    assert excinfo.value.status_code == RSVP_CLOSED[0]
    unchanged = db_session.query(Rsvp).filter_by(event_id=past.id).one()
    assert unchanged.response == "yes"


def _add_guest(
    db_session: Session,
    event_id: str,
    *,
    name: str,
    email: str,
    response: str,
    extra_guests: int = 0,
) -> Rsvp:
    rsvp = Rsvp(
        id=str(uuid4()),
        event_id=event_id,
        name=name,
        email=email,
        response=response,
        extra_guests=extra_guests,
        answered_at=datetime.now(UTC),
    )
    db_session.add(rsvp)
    db_session.commit()
    return rsvp


def test_ac034_guest_list_shows_every_guest_and_a_yes_plus_extras_headcount(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    _add_guest(
        db_session,
        created.id,
        name="Ana Souza",
        email="ana@example.com",
        response="yes",
        extra_guests=2,
    )
    _add_guest(db_session, created.id, name="Ben Lee", email="ben@example.com", response="no")
    _add_guest(
        db_session,
        created.id,
        name="Cara Diaz",
        email="cara@example.com",
        response="maybe",
        extra_guests=1,
    )

    result = list_rsvps(created.id, owner, db_session, None)

    names = {guest.name for guest in result.guests}
    assert names == {"Ana Souza", "Ben Lee", "Cara Diaz"}
    emails = {guest.email for guest in result.guests}
    assert emails == {"ana@example.com", "ben@example.com", "cara@example.com"}
    assert result.headcount == 3


def test_ac034_guest_list_is_empty_with_zero_headcount_when_there_are_no_rsvps(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    result = list_rsvps(created.id, owner, db_session, None)

    assert result.guests == []
    assert result.headcount == 0


def test_ac035_filtering_by_response_returns_only_matching_guests(db_session: Session) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    _add_guest(
        db_session,
        created.id,
        name="Ana Souza",
        email="ana@example.com",
        response="yes",
        extra_guests=2,
    )
    _add_guest(db_session, created.id, name="Ben Lee", email="ben@example.com", response="no")
    _add_guest(
        db_session,
        created.id,
        name="Cara Diaz",
        email="cara@example.com",
        response="maybe",
        extra_guests=1,
    )

    result = list_rsvps(created.id, owner, db_session, "Yes")

    assert [guest.name for guest in result.guests] == ["Ana Souza"]
    # The headcount still counts every Yes answer, regardless of the filter applied.
    assert result.headcount == 3


def test_ac035_an_invalid_response_filter_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    with pytest.raises(HTTPException) as excinfo:
        list_rsvps(created.id, owner, db_session, "Invalid")

    assert excinfo.value.status_code == GUEST_LIST_RESPONSE_FILTER_INVALID[0]


def test_ac036_viewing_another_organisers_guest_list_is_refused_and_hides_emails(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    _add_guest(db_session, created.id, name="Dana Smith", email="dana@example.com", response="yes")

    with pytest.raises(HTTPException) as excinfo:
        list_rsvps(created.id, stranger, db_session, None)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
    assert "dana@example.com" not in str(excinfo.value.detail)


def _csv_rows(csv_text: str) -> list[list[str]]:
    import csv as csv_module
    import io as io_module

    return list(csv_module.reader(io_module.StringIO(csv_text)))


def test_ac037_exports_each_guests_name_email_response_extras_and_answer_time(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    _add_guest(
        db_session,
        created.id,
        name="Luis Vega",
        email="luis@example.com",
        response="yes",
        extra_guests=2,
    )
    _add_guest(db_session, created.id, name="Ana Rios", email="ana@example.com", response="no")
    _add_guest(
        db_session,
        created.id,
        name="Sam Cole",
        email="sam@example.com",
        response="maybe",
        extra_guests=1,
    )

    result = export_rsvps_csv(created.id, owner, db_session)

    rows = _csv_rows(result.body.decode())
    assert rows[0] == ["name", "email", "response", "extra_guests", "answered_at"]
    data_rows = rows[1:]
    assert len(data_rows) == 3
    by_name = {row[0]: row for row in data_rows}
    assert by_name["Luis Vega"][1:4] == ["luis@example.com", "yes", "2"]
    assert by_name["Ana Rios"][1:4] == ["ana@example.com", "no", "0"]
    assert by_name["Sam Cole"][1:4] == ["sam@example.com", "maybe", "1"]
    assert all(row[4] for row in data_rows)


def test_ac037_an_event_with_no_rsvps_exports_only_the_header_row(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)

    result = export_rsvps_csv(created.id, owner, db_session)

    rows = _csv_rows(result.body.decode())
    assert rows == [["name", "email", "response", "extra_guests", "answered_at"]]


def test_ac038_exporting_one_event_excludes_another_events_guests(
    db_session: Session,
) -> None:
    owner = _organiser(db_session)
    first = create_event(_valid_request(title="Annual Meetup"), owner, db_session)
    second = create_event(_valid_request(title="Workshop"), owner, db_session)
    _add_guest(db_session, first.id, name="Luis Vega", email="luis@example.com", response="yes")
    _add_guest(db_session, second.id, name="Tom Reed", email="tom@example.com", response="yes")

    result = export_rsvps_csv(second.id, owner, db_session)

    rows = _csv_rows(result.body.decode())
    data_rows = rows[1:]
    assert len(data_rows) == 1
    assert data_rows[0][0] == "Tom Reed"
    assert "Luis Vega" not in result.body.decode()
    assert "luis@example.com" not in result.body.decode()


def test_ac038_exporting_another_organisers_event_is_refused(db_session: Session) -> None:
    owner = _organiser(db_session)
    stranger = _organiser(db_session)
    created = create_event(_valid_request(), owner, db_session)
    _add_guest(db_session, created.id, name="Mia Park", email="mia@example.com", response="yes")

    with pytest.raises(HTTPException) as excinfo:
        export_rsvps_csv(created.id, stranger, db_session)

    assert excinfo.value.status_code == EVENT_NOT_FOUND[0]
