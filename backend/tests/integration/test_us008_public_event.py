"""Public event page integration tests (US-008): AC-019, AC-020, AC-021.

Each case calls GET /public/events/{token} with no session or authentication header.
The event and its RSVPs are made through the API (POST /events as a signed-in
organiser, then POST /public/events/{token}/rsvps as a guest), the same way the
US-004/US-005/US-006 tests already do, since no other way to create data is given. The
exact field names come from the API spec (PublicEventResponse): title, description,
location, date, time, timezone, isOpen.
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
        "title": "Annual Tea Party",
        "description": "A relaxed afternoon tea celebrating our volunteers.",
        "location": "The Garden Hall, 12 Rose Street, London",
        "date": "2027-03-15",
        "time": "15:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }
    payload.update(overrides)
    response = client.post("/events", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 201, response.text
    return response.json()


def _rsvp(client: TestClient, public_token: str, *, name: str, email: str, response: str) -> None:
    """One guest's answer on an event's public RSVP page."""
    result = client.post(
        f"/public/events/{public_token}/rsvps",
        json={"name": name, "email": email, "response": response},
    )
    assert result.status_code in (200, 201), result.text


def test_tc066_public_event_endpoint_returns_full_details_in_event_timezone(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "organiser-tc066@example.com")
    event = _create_event(client, organiser_token)
    public_token = event["publicToken"]

    response = client.get(f"/public/events/{public_token}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["title"] == "Annual Tea Party"
    assert body["date"] == "2027-03-15"
    assert body["time"] == "15:00"
    assert body["location"] == "The Garden Hall, 12 Rose Street, London"
    assert body["description"] == "A relaxed afternoon tea celebrating our volunteers."
    assert body["timezone"] == "Europe/London"


def test_tc068_public_event_endpoint_omits_attendee_data(client: TestClient) -> None:
    organiser_token, _pw = _signup(client, "organiser-tc068@example.com")
    event = _create_event(
        client,
        organiser_token,
        title="Product Launch",
        description=None,
        location="99 Launch Avenue",
        date="2027-04-01",
        time="09:00",
    )
    public_token = event["publicToken"]

    _rsvp(client, public_token, name="Maria", email="maria@example.com", response="yes")
    _rsvp(client, public_token, name="Tom", email="tom@example.com", response="no")

    response = client.get(f"/public/events/{public_token}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["title"] == "Product Launch"
    text = response.text.lower()
    assert "maria" not in text
    assert "tom" not in text
    assert "maria@example.com" not in text
    assert "tom@example.com" not in text
    assert "yescount" not in text
    assert "nocount" not in text
    assert "maybecount" not in text


def test_tc070_public_event_endpoint_reports_not_found_for_unknown_token(
    client: TestClient,
) -> None:
    response = client.get("/public/events/nonexist-token-000000")

    assert response.status_code == 404
    assert response.text.strip() != ""


def test_tc072_public_event_endpoint_returns_identical_complete_data_for_a_mobile_client(
    client: TestClient,
) -> None:
    organiser_token, _pw = _signup(client, "organiser-tc072@example.com")
    event = _create_event(client, organiser_token)
    public_token = event["publicToken"]

    mobile_user_agent = (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    )

    response = client.get(
        f"/public/events/{public_token}", headers={"User-Agent": mobile_user_agent}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["title"] == "Annual Tea Party"
    assert body["date"] == "2027-03-15"
    assert body["time"] == "15:00"
    assert body["location"] == "The Garden Hall, 12 Rose Street, London"
    assert body["description"] == "A relaxed afternoon tea celebrating our volunteers."
