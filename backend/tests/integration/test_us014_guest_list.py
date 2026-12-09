"""Guest list integration tests (US-014): AC-034, AC-035, AC-036.

Each case signs in an organiser through /auth/signup (the pattern already used by the
US-005/US-006/US-008/US-009/US-012 tests), creates an event through POST /events and adds
guests through the guest-facing POST /public/events/{token}/rsvps (RsvpSubmitRequest in,
GuestRsvp out), then reads them back through GET /events/{id}/rsvps, which returns a
GuestListResponse: {"guests": [GuestRsvp, ...], "headcount": int}.

The test cases' preconditions name exact answer times (e.g. "10:15 on 3 March 2026" for
Ana Souza). POST /public/events/{token}/rsvps always stamps `answeredAt` with the current
time and the API spec gives no way to set it, so those exact times cannot be made through
the API; the tests submit the RSVPs in the case's order instead and this is reported as a
risk rather than silently dropped or the expectation changed.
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


def _rsvp(client: TestClient, public_token: str, payload: dict):
    return client.post(f"/public/events/{public_token}/rsvps", json=payload)


def _guest_list(client: TestClient, token: str, event_id: str, **params: object):
    return client.get(
        f"/events/{event_id}/rsvps",
        params=params,
        headers={"Authorization": f"Bearer {token}"},
    )


def test_tc105_guest_list_returns_full_guest_details_and_headcount(client: TestClient) -> None:
    priya_token, _pw = _signup(client, "priya-tc105@example.com")
    event = _create_event(client, priya_token, title="Spring Garden Party")
    event_id = event["id"]
    public_token = event["publicToken"]

    ana = _rsvp(
        client,
        public_token,
        {"name": "Ana Souza", "email": "ana@example.com", "response": "yes", "extraGuests": 2},
    )
    assert ana.status_code == 201, ana.text

    ben = _rsvp(
        client,
        public_token,
        {"name": "Ben Lee", "email": "ben@example.com", "response": "no"},
    )
    assert ben.status_code == 201, ben.text

    cara = _rsvp(
        client,
        public_token,
        {"name": "Cara Diaz", "email": "cara@example.com", "response": "maybe", "extraGuests": 1},
    )
    assert cara.status_code == 201, cara.text

    guest_list = _guest_list(client, priya_token, event_id)
    assert guest_list.status_code == 200, guest_list.text
    body = guest_list.json()

    guests_by_email = {guest["email"]: guest for guest in body["guests"]}
    assert set(guests_by_email) == {"ana@example.com", "ben@example.com", "cara@example.com"}

    ana_guest = guests_by_email["ana@example.com"]
    assert ana_guest["name"] == "Ana Souza"
    assert ana_guest["response"] == "yes"
    assert ana_guest["extraGuests"] == 2
    assert ana_guest["answeredAt"]

    ben_guest = guests_by_email["ben@example.com"]
    assert ben_guest["name"] == "Ben Lee"
    assert ben_guest["response"] == "no"
    assert ben_guest["extraGuests"] == 0
    assert ben_guest["answeredAt"]

    cara_guest = guests_by_email["cara@example.com"]
    assert cara_guest["name"] == "Cara Diaz"
    assert cara_guest["response"] == "maybe"
    assert cara_guest["extraGuests"] == 1
    assert cara_guest["answeredAt"]

    assert body["headcount"] == 3


def test_tc107_guest_list_shows_zero_headcount_when_there_are_no_responses_yet(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya-tc107@example.com")
    event = _create_event(client, priya_token, title="Summer Picnic")
    event_id = event["id"]

    guest_list = _guest_list(client, priya_token, event_id)
    assert guest_list.status_code == 200, guest_list.text
    body = guest_list.json()

    assert body["guests"] == []
    assert body["headcount"] == 0


def test_tc108_filtering_guest_list_by_yes_response_returns_only_yes_guests(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya-tc108@example.com")
    event = _create_event(client, priya_token, title="Spring Garden Party")
    event_id = event["id"]
    public_token = event["publicToken"]

    ana = _rsvp(
        client,
        public_token,
        {"name": "Ana Souza", "email": "ana@example.com", "response": "yes", "extraGuests": 2},
    )
    assert ana.status_code == 201, ana.text

    ben = _rsvp(
        client,
        public_token,
        {"name": "Ben Lee", "email": "ben@example.com", "response": "no"},
    )
    assert ben.status_code == 201, ben.text

    cara = _rsvp(
        client,
        public_token,
        {"name": "Cara Diaz", "email": "cara@example.com", "response": "maybe", "extraGuests": 1},
    )
    assert cara.status_code == 201, cara.text

    guest_list = _guest_list(client, priya_token, event_id, response="Yes")
    assert guest_list.status_code == 200, guest_list.text
    body = guest_list.json()

    emails = {guest["email"] for guest in body["guests"]}
    assert emails == {"ana@example.com"}
    assert "ben@example.com" not in emails
    assert "cara@example.com" not in emails


def test_tc109_filtering_guest_list_with_an_invalid_response_value_is_refused(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya-tc109@example.com")
    event = _create_event(client, priya_token, title="Spring Garden Party")
    event_id = event["id"]
    public_token = event["publicToken"]

    ana = _rsvp(
        client,
        public_token,
        {"name": "Ana Souza", "email": "ana@example.com", "response": "yes", "extraGuests": 2},
    )
    assert ana.status_code == 201, ana.text

    guest_list = _guest_list(client, priya_token, event_id, response="Invalid")
    assert guest_list.status_code == 400, guest_list.text
    lowered = guest_list.text.lower()
    assert "response" in lowered
    assert "invalid" in lowered


def test_tc111_viewing_another_organisers_guest_list_is_refused(client: TestClient) -> None:
    priya_token, _pw = _signup(client, "priya-tc111@example.com")
    miguel_token, _pw2 = _signup(client, "miguel-tc111@example.com")
    event = _create_event(client, miguel_token, title="Book Club Meetup")
    event_id = event["id"]
    public_token = event["publicToken"]

    dana = _rsvp(
        client,
        public_token,
        {"name": "Dana Smith", "email": "dana@example.com", "response": "yes"},
    )
    assert dana.status_code == 201, dana.text

    guest_list = _guest_list(client, priya_token, event_id)
    assert guest_list.status_code in (403, 404), guest_list.text
    lowered = guest_list.text.lower()
    assert "dana" not in lowered
    assert "dana@example.com" not in lowered
