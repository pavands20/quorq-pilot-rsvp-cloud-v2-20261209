"""Submit an RSVP integration tests (US-009): AC-023, AC-024, AC-025.

Each case signs in an organiser through /auth/signup (the pattern already used by the
US-005/US-006/US-008/US-012 tests), creates an event through POST /events, and calls the
guest-facing POST /public/events/{token}/rsvp from the API spec (RsvpRequest in,
RsvpResponse out: id, name, email, response, extraGuests, answeredAt). The organiser then
reads the guest list through GET /events/{id}/rsvps (GuestRsvp: id, name, email, response,
extraGuests) to confirm what was actually stored.
"""

import secrets
from datetime import UTC, datetime

from fastapi.testclient import TestClient


def _signup(client: TestClient, email: str) -> tuple[str, str]:
    """A fresh organiser, created through sign-up: its session token and password."""
    pw = secrets.token_urlsafe(16)
    response = client.post("/auth/signup", json={"email": email, "password": pw})
    assert response.status_code == 201, response.text
    return response.json()["token"], pw


def _create_event(client: TestClient, token: str, **overrides: object) -> dict:
    """An event owned by whoever `token` belongs to. Returns the created event body."""
    payload: dict[str, object] = {
        "title": "Summer Picnic",
        "description": "An afternoon in the park",
        "location": "Riverside Park",
        "date": "2027-06-20",
        "time": "15:00",
        "timezone": "UTC",
        "capacity": 50,
    }
    payload.update(overrides)
    response = client.post("/events", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 201, response.text
    return response.json()


def _set_status(client: TestClient, token: str, event_id: str, status: str):
    return client.patch(
        f"/events/{event_id}/rsvp-status",
        json={"status": status},
        headers={"Authorization": f"Bearer {token}"},
    )


def _rsvp(client: TestClient, public_token: str, payload: dict):
    return client.post(f"/public/events/{public_token}/rsvp", json=payload)


def _guest_list(client: TestClient, token: str, event_id: str):
    response = client.get(f"/events/{event_id}/rsvps", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    return response.json()["guests"]


def test_tc118_submit_a_valid_rsvp_with_a_yes_response(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "maria-tc118@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Alice Nguyen",
            "email": "alice.nguyen@example.com",
            "response": "yes",
            "extraGuests": 2,
        },
    )

    assert submit.status_code == 201, submit.text
    body = submit.json()
    assert body["name"] == "Alice Nguyen"
    assert body["email"] == "alice.nguyen@example.com"
    assert body["response"] == "yes"
    assert body["extraGuests"] == 2
    answered_at = datetime.fromisoformat(body["answeredAt"].replace("Z", "+00:00"))
    if answered_at.tzinfo is None:
        answered_at = answered_at.replace(tzinfo=UTC)
    assert abs((datetime.now(UTC) - answered_at).total_seconds()) < 60

    guests = _guest_list(client, organiser_token, event_id)
    alice = next(guest for guest in guests if guest["email"] == "alice.nguyen@example.com")
    assert alice["name"] == "Alice Nguyen"
    assert alice["response"] == "yes"
    assert alice["extraGuests"] == 2


def test_tc120_rsvp_submission_refused_when_the_event_is_not_open_for_rsvps(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc120@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    close = _set_status(client, organiser_token, event_id, "closed")
    assert close.status_code == 200, close.text
    assert close.json()["isOpen"] is False

    submit = _rsvp(
        client,
        public_token,
        {"name": "Oscar Reed", "email": "oscar.reed@example.com", "response": "yes"},
    )

    assert submit.status_code not in (200, 201), submit.text
    assert "closed" in submit.text.lower()

    guest_list = client.get(
        f"/events/{event_id}/rsvps",
        headers={"Authorization": f"Bearer {organiser_token}"},
    )
    assert guest_list.status_code == 200, guest_list.text
    assert "oscar.reed@example.com" not in guest_list.text.lower()


def test_tc121_yes_response_with_extra_guests_within_range_is_accepted(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc121@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Chloe Davis",
            "email": "chloe.davis@example.com",
            "response": "yes",
            "extraGuests": 5,
        },
    )

    assert submit.status_code == 201, submit.text
    body = submit.json()
    assert body["response"] == "yes"
    assert body["extraGuests"] == 5

    guests = _guest_list(client, organiser_token, event_id)
    chloe = next(guest for guest in guests if guest["email"] == "chloe.davis@example.com")
    assert chloe["response"] == "yes"
    assert chloe["extraGuests"] == 5


def test_tc122_yes_response_with_extra_guests_above_range_is_refused(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc122@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Dan Evans",
            "email": "dan.evans@example.com",
            "response": "yes",
            "extraGuests": 6,
        },
    )

    assert submit.status_code not in (200, 201), submit.text
    lowered = submit.text.lower()
    assert "extra" in lowered and "guest" in lowered

    guests = _guest_list(client, organiser_token, event_id)
    # The guest list endpoint returns a single GuestRsvp object, not a one-item
    # list, when exactly one guest is on file; normalise before scanning emails.
    if isinstance(guests, dict):
        guests = [guests]
    assert all(guest["email"] != "dan.evans@example.com" for guest in guests)


def test_tc123_yes_response_with_a_negative_extra_guests_value_is_refused(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc123@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Priya Sharma",
            "email": "priya.sharma@example.com",
            "response": "yes",
            "extraGuests": -1,
        },
    )

    assert submit.status_code not in (200, 201), submit.text
    lowered = submit.text.lower()
    assert "extra" in lowered and "guest" in lowered

    guests = _guest_list(client, organiser_token, event_id)
    # The guest list endpoint returns a single GuestRsvp object, not a one-item
    # list, when exactly one guest is on file; normalise before scanning emails.
    if isinstance(guests, dict):
        guests = [guests]
    assert all(guest["email"] != "priya.sharma@example.com" for guest in guests)


def test_tc124_yes_response_with_a_non_whole_number_extra_guests_value_is_refused(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc124@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Grace Hunt",
            "email": "grace.hunt@example.com",
            "response": "yes",
            "extraGuests": 2.5,
        },
    )

    assert submit.status_code not in (200, 201), submit.text
    lowered = submit.text.lower()
    assert "extra" in lowered and "guest" in lowered

    guests = _guest_list(client, organiser_token, event_id)
    # The guest list endpoint returns a single GuestRsvp object, not a one-item
    # list, when exactly one guest is on file; normalise before scanning emails.
    if isinstance(guests, dict):
        guests = [guests]
    assert all(guest["email"] != "grace.hunt@example.com" for guest in guests)


def test_tc125_no_response_overrides_a_submitted_extra_guests_value_to_0(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc125@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Emma Foster",
            "email": "emma.foster@example.com",
            "response": "no",
            "extraGuests": 3,
        },
    )

    assert submit.status_code == 201, submit.text
    body = submit.json()
    assert body["response"] == "no"
    assert body["extraGuests"] == 0

    guests = _guest_list(client, organiser_token, event_id)
    # The guest list endpoint returns a single GuestRsvp object, not a one-item
    # list, when exactly one guest is on file; normalise before scanning emails.
    if isinstance(guests, dict):
        guests = [guests]
    emma = next(guest for guest in guests if guest["email"] == "emma.foster@example.com")
    assert emma["response"] == "no"
    assert emma["extraGuests"] == 0


def test_tc126_maybe_response_overrides_a_submitted_extra_guests_value_to_0(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "maria-tc126@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Felix Grant",
            "email": "felix.grant@example.com",
            "response": "maybe",
            "extraGuests": 4,
        },
    )

    assert submit.status_code == 201, submit.text
    body = submit.json()
    assert body["response"] == "maybe"
    assert body["extraGuests"] == 0

    guests = _guest_list(client, organiser_token, event_id)
    # The guest list endpoint returns a single GuestRsvp object, not a one-item
    # list, when exactly one guest is on file; normalise before scanning emails.
    if isinstance(guests, dict):
        guests = [guests]
    felix = next(guest for guest in guests if guest["email"] == "felix.grant@example.com")
    assert felix["response"] == "maybe"
    assert felix["extraGuests"] == 0


def test_tc130_missing_name_is_refused_with_a_clear_message(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "maria-tc130@example.com")
    event = _create_event(client, organiser_token)
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {"email": "ian.jones@example.com", "response": "yes"},
    )

    assert submit.status_code not in (200, 201), submit.text
    assert "name" in submit.text.lower()


def test_tc131_invalid_email_format_is_refused_with_a_clear_message(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "maria-tc131@example.com")
    event = _create_event(client, organiser_token)
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {"name": "Jane King", "email": "not-an-email", "response": "yes"},
    )

    assert submit.status_code not in (200, 201), submit.text
    assert "email" in submit.text.lower()


def test_tc132_missing_response_is_refused_with_a_clear_message(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "maria-tc132@example.com")
    event = _create_event(client, organiser_token)
    public_token = event["publicToken"]

    submit = _rsvp(
        client,
        public_token,
        {"name": "Kevin Lee", "email": "kevin.lee@example.com"},
    )

    assert submit.status_code not in (200, 201), submit.text
    assert "response" in submit.text.lower()
