"""RSVP capacity enforcement integration tests (US-011): AC-028, AC-029, AC-030.

Each case signs in an organiser through /auth/signup (the pattern already used by the
US-005/US-006/US-008/US-009/US-010/US-012 tests), creates an event through POST /events
with a given capacity, seeds existing Yes RSVPs through the guest-facing
POST /public/events/{token}/rsvp, then submits the case's RSVP and reads the guest list
back through GET /events/{id}/rsvps (GuestRsvp: id, name, email, response, extraGuests)
to confirm what was actually stored.
"""

import secrets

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
        "title": "Autumn Picnic",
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


def _rsvp(client: TestClient, public_token: str, payload: dict):
    return client.post(f"/public/events/{public_token}/rsvp", json=payload)


def _guest_list(client: TestClient, token: str, event_id: str):
    response = client.get(f"/events/{event_id}/rsvps", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    return response.json()


def test_tc097_new_yes_refused_when_capacity_already_reached(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "priya-tc097@example.com")
    event = _create_event(client, organiser_token, capacity=3)
    event_id = event["id"]
    public_token = event["publicToken"]

    alice = _rsvp(
        client,
        public_token,
        {"name": "Alice", "email": "alice.tc097@example.com", "response": "yes", "extraGuests": 0},
    )
    assert alice.status_code == 201, alice.text

    bob = _rsvp(
        client,
        public_token,
        {"name": "Bob", "email": "bob.tc097@example.com", "response": "yes", "extraGuests": 2},
    )
    assert bob.status_code == 201, bob.text

    charlie = _rsvp(
        client,
        public_token,
        {"name": "Charlie", "email": "charlie@example.com", "response": "yes", "extraGuests": 0},
    )

    assert charlie.status_code not in (200, 201), charlie.text
    assert "This event is full" in charlie.text

    guests = _guest_list(client, organiser_token, event_id)
    assert all(guest["email"] != "charlie@example.com" for guest in guests)
    yes_guests = [guest for guest in guests if guest["response"] == "yes"]
    assert len(yes_guests) == 2
    headcount = sum(1 + guest["extraGuests"] for guest in yes_guests)
    assert headcount == 3


def test_tc098_increasing_extras_beyond_remaining_space_is_refused(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "priya-tc098@example.com")
    event = _create_event(client, organiser_token, capacity=5)
    event_id = event["id"]
    public_token = event["publicToken"]

    dana = _rsvp(
        client,
        public_token,
        {"name": "Dana", "email": "dana@example.com", "response": "yes", "extraGuests": 1},
    )
    assert dana.status_code == 201, dana.text

    eli = _rsvp(
        client,
        public_token,
        {"name": "Eli", "email": "eli.tc098@example.com", "response": "yes", "extraGuests": 1},
    )
    assert eli.status_code == 201, eli.text

    dana_again = _rsvp(
        client,
        public_token,
        {"name": "Dana", "email": "dana@example.com", "response": "yes", "extraGuests": 3},
    )

    assert dana_again.status_code not in (200, 201), dana_again.text
    assert "This event is full" in dana_again.text

    guest_list = _guest_list(client, organiser_token, event_id)
    guests = guest_list["guests"]
    dana_entry = next(guest for guest in guests if guest["email"] == "dana@example.com")
    assert dana_entry["response"] == "yes"
    assert dana_entry["extraGuests"] == 1

    yes_guests = [guest for guest in guests if guest["response"] == "yes"]
    headcount = sum(1 + guest["extraGuests"] for guest in yes_guests)
    assert headcount == 4
    assert guest_list["headcount"] == 4


def test_tc100_no_is_accepted_on_a_full_event(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "priya-tc100@example.com")
    event = _create_event(client, organiser_token, capacity=2)
    event_id = event["id"]
    public_token = event["publicToken"]

    ivy = _rsvp(
        client,
        public_token,
        {"name": "Ivy", "email": "ivy.tc100@example.com", "response": "yes", "extraGuests": 0},
    )
    assert ivy.status_code == 201, ivy.text

    jack = _rsvp(
        client,
        public_token,
        {"name": "Jack", "email": "jack.tc100@example.com", "response": "yes", "extraGuests": 1},
    )
    assert jack.status_code == 201, jack.text

    kim = _rsvp(
        client,
        public_token,
        {"name": "Kim", "email": "kim@example.com", "response": "no"},
    )

    assert kim.status_code == 201, kim.text
    assert kim.json()["response"] == "no"

    guests = _guest_list(client, organiser_token, event_id)
    kim_entry = next(guest for guest in guests if guest["email"] == "kim@example.com")
    assert kim_entry["response"] == "no"
    yes_guests = [guest for guest in guests if guest["response"] == "yes"]
    headcount = sum(1 + guest["extraGuests"] for guest in yes_guests)
    assert headcount == 2


def test_tc101_maybe_is_accepted_on_a_full_event(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "priya-tc101@example.com")
    event = _create_event(client, organiser_token, capacity=2)
    event_id = event["id"]
    public_token = event["publicToken"]

    nina = _rsvp(
        client,
        public_token,
        {"name": "Nina", "email": "nina.tc101@example.com", "response": "yes", "extraGuests": 0},
    )
    assert nina.status_code == 201, nina.text

    omar = _rsvp(
        client,
        public_token,
        {"name": "Omar", "email": "omar.tc101@example.com", "response": "yes", "extraGuests": 1},
    )
    assert omar.status_code == 201, omar.text

    pia = _rsvp(
        client,
        public_token,
        {"name": "Pia", "email": "pia@example.com", "response": "maybe"},
    )

    assert pia.status_code == 201, pia.text
    assert pia.json()["response"] == "maybe"

    guests = _guest_list(client, organiser_token, event_id)
    pia_entry = next(guest for guest in guests if guest["email"] == "pia@example.com")
    assert pia_entry["response"] == "maybe"
    yes_guests = [guest for guest in guests if guest["response"] == "yes"]
    headcount = sum(1 + guest["extraGuests"] for guest in yes_guests)
    assert headcount == 2


def test_tc103_yes_accepted_on_event_with_no_capacity_set_however_many_yes_answers_exist(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "priya-tc103@example.com")
    event = _create_event(client, organiser_token, capacity=None)
    event_id = event["id"]
    public_token = event["publicToken"]

    for index in range(50):
        existing = _rsvp(
            client,
            public_token,
            {
                "name": f"Guest {index}",
                "email": f"guest{index}.tc103@example.com",
                "response": "yes",
                "extraGuests": 0,
            },
        )
        assert existing.status_code == 201, existing.text

    liam = _rsvp(
        client,
        public_token,
        {"name": "Liam", "email": "liam@example.com", "response": "yes", "extraGuests": 5},
    )

    assert liam.status_code == 201, liam.text
    body = liam.json()
    assert body["response"] == "yes"
    assert body["extraGuests"] == 5

    guest_list = _guest_list(client, organiser_token, event_id)
    guests = guest_list["guests"]
    liam_entry = next(guest for guest in guests if guest["email"] == "liam@example.com")
    assert liam_entry["response"] == "yes"
    assert liam_entry["extraGuests"] == 5
    yes_guests = [guest for guest in guests if guest["response"] == "yes"]
    assert len(yes_guests) == 51
    headcount = sum(1 + guest["extraGuests"] for guest in yes_guests)
    assert headcount == 55
    assert guest_list["headcount"] == 55
