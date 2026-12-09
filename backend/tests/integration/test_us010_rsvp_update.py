"""RSVP update-by-email integration tests (US-010): AC-026, AC-027.

Each case signs in an organiser through /auth/signup (the pattern already used by the
US-005/US-006/US-008/US-009/US-012 tests), creates an event through POST /events, and
calls the guest-facing POST /public/events/{token}/rsvp from the API spec (RsvpRequest
in, RsvpResponse out: id, name, email, response, extraGuests, answeredAt). The organiser
then reads the guest list through GET /events/{id}/rsvps (GuestRsvp: id, name, email,
response, extraGuests) to confirm what was actually stored.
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
        "title": "Spring Picnic",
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


def test_tc113_resubmitting_with_the_same_email_updates_the_existing_rsvp(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "omar-tc113@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    first = _rsvp(
        client,
        public_token,
        {
            "name": "Alice Wong",
            "email": "alice@example.com",
            "response": "yes",
            "extraGuests": 2,
        },
    )
    assert first.status_code == 201, first.text
    first_body = first.json()
    assert first_body["name"] == "Alice Wong"
    assert first_body["response"] == "yes"
    assert first_body["extraGuests"] == 2

    second = _rsvp(
        client,
        public_token,
        {
            "name": "Alice W.",
            "email": "alice@example.com",
            "response": "maybe",
            "extraGuests": 0,
        },
    )
    assert second.status_code in (200, 201), second.text
    second_body = second.json()
    assert second_body["name"] == "Alice W."
    assert second_body["response"] == "maybe"
    assert second_body["extraGuests"] == 0

    guest_list = _guest_list(client, organiser_token, event_id)
    guests = guest_list["guests"]
    matching = [guest for guest in guests if guest["email"] == "alice@example.com"]
    assert len(matching) == 1, guest_list
    alice = matching[0]
    assert alice["name"] == "Alice W."
    assert alice["response"] == "maybe"
    assert alice["extraGuests"] == 0
    assert guest_list["headcount"] == 0, guest_list


def test_tc115_a_new_email_creates_a_separate_guest_entry(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "omar-tc115@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    existing = _rsvp(
        client,
        public_token,
        {
            "name": "Alice Wong",
            "email": "alice@example.com",
            "response": "yes",
            "extraGuests": 2,
        },
    )
    assert existing.status_code == 201, existing.text

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Bob Lee",
            "email": "bob@example.com",
            "response": "yes",
            "extraGuests": 1,
        },
    )
    assert submit.status_code == 201, submit.text
    body = submit.json()
    assert body["name"] == "Bob Lee"
    assert body["email"] == "bob@example.com"
    assert body["response"] == "yes"
    assert body["extraGuests"] == 1

    guests = _guest_list(client, organiser_token, event_id)["guests"]
    alice = next(guest for guest in guests if guest["email"] == "alice@example.com")
    bob = next(guest for guest in guests if guest["email"] == "bob@example.com")
    assert alice["name"] == "Alice Wong"
    assert alice["response"] == "yes"
    assert alice["extraGuests"] == 2
    assert bob["name"] == "Bob Lee"
    assert bob["response"] == "yes"
    assert bob["extraGuests"] == 1

    yes_count = sum(1 for guest in guests if guest["response"] == "yes")
    assert yes_count >= 2


def test_tc117_a_distinct_new_email_is_a_separate_entry_from_the_original(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "omar-tc117@example.com")
    event = _create_event(client, organiser_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    existing = _rsvp(
        client,
        public_token,
        {
            "name": "Alice Wong",
            "email": "alice@example.com",
            "response": "yes",
            "extraGuests": 2,
        },
    )
    assert existing.status_code == 201, existing.text

    submit = _rsvp(
        client,
        public_token,
        {
            "name": "Alice Wong",
            "email": "alice.wong@example.com",
            "response": "no",
            "extraGuests": 0,
        },
    )
    assert submit.status_code == 201, submit.text
    body = submit.json()
    assert body["email"] == "alice.wong@example.com"
    assert body["response"] == "no"
    assert body["extraGuests"] == 0

    guests = _guest_list(client, organiser_token, event_id)["guests"]
    original = next(guest for guest in guests if guest["email"] == "alice@example.com")
    new_entry = next(guest for guest in guests if guest["email"] == "alice.wong@example.com")
    assert original["response"] == "yes"
    assert original["extraGuests"] == 2
    assert new_entry["name"] == "Alice Wong"
    assert new_entry["response"] == "no"
    assert new_entry["extraGuests"] == 0
    assert original["id"] != new_entry["id"]
