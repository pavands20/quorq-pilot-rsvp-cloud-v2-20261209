"""Protect organiser pages behind a valid session (US-003): AC-007, AC-008.

Calls the events endpoints directly, with no session token, a forged token or an
expired one, and proves organiser data is neither readable nor changeable. Each
organiser account is made through POST /auth/signup (this sprint's work, same as
US-001/US-002), which also signs the new organiser in.
"""

import secrets
import time

from fastapi.testclient import TestClient


def _signup(client: TestClient, email: str) -> tuple[str, str]:
    """A fresh organiser, created through sign-up: its session token and password."""
    pw = secrets.token_urlsafe(16)
    response = client.post("/auth/signup", json={"email": email, "password": pw})
    assert response.status_code == 201, response.text
    return response.json()["token"], pw


def _create_event(client: TestClient, token: str, title: str = "Sample Event") -> str:
    """An event owned by whoever `token` belongs to. Returns its id."""
    payload = {
        "title": title,
        "location": "Community Hall",
        "date": "2027-03-20",
        "time": "18:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }
    response = client.post("/events", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_tc019_listing_events_without_a_session_token_is_refused(client: TestClient) -> None:
    response = client.get("/events")

    assert response.status_code == 401
    assert "sign" in response.text.lower()
    assert not isinstance(response.json(), list)


def test_tc020_requesting_a_single_event_without_a_session_token_is_refused(
    client: TestClient,
) -> None:
    token, _pw = _signup(client, "dave@example.com")
    event_id = _create_event(client, token, title="Dave's Private Event")

    response = client.get(f"/events/{event_id}")

    assert response.status_code == 401
    assert "sign" in response.text.lower()
    assert "Dave's Private Event" not in response.text


def test_tc021_creating_an_event_without_a_session_token_is_refused(
    client: TestClient,
) -> None:
    payload = {
        "title": "Annual Meetup",
        "capacity": 50,
        "date": "2027-03-20",
        "time": "18:00",
        "timezone": "Europe/London",
    }

    response = client.post("/events", json=payload)

    assert response.status_code == 401
    assert "id" not in response.json()


def test_tc022_request_with_a_forged_session_token_is_refused(client: TestClient) -> None:
    response = client.get("/events", headers={"Authorization": "Bearer forged-token-abc123"})

    assert response.status_code == 401
    assert "sign" in response.text.lower()
    assert not isinstance(response.json(), list)


def test_tc024_using_an_expired_session_to_list_events_is_refused(
    client: TestClient, monkeypatch
) -> None:
    # shortcut: assumes the app reads SESSION_TTL_SECONDS per request to size new
    # sessions, matching the pattern already used for US-002's expiry test; if the
    # backend names its TTL setting differently this will need to change to match,
    # but the case's expectation (expired token is refused) stays.
    monkeypatch.setenv("SESSION_TTL_SECONDS", "2")
    token, _pw = _signup(client, "emma@example.com")

    time.sleep(3)

    response = client.get("/events", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert "sign" in response.text.lower()
    assert not isinstance(response.json(), list)


def test_tc025_using_an_expired_session_to_edit_an_event_is_refused(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setenv("SESSION_TTL_SECONDS", "2")
    token, pw = _signup(client, "emma@example.com")
    event_id = _create_event(client, token, title="Emma's Original Title")

    time.sleep(3)

    response = client.patch(
        f"/events/{event_id}",
        json={"title": "Updated Title"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401

    fresh_signin = client.post("/auth/signin", json={"email": "emma@example.com", "password": pw})
    assert fresh_signin.status_code == 200
    fresh_token = fresh_signin.json()["token"]

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {fresh_token}"})
    assert check.status_code == 200
    assert check.json()["title"] == "Emma's Original Title"


def test_tc026_using_an_expired_session_to_delete_an_event_is_refused(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setenv("SESSION_TTL_SECONDS", "2")
    token, pw = _signup(client, "frank@example.com")
    event_id = _create_event(client, token, title="Frank's Event")

    time.sleep(3)

    response = client.delete(f"/events/{event_id}", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401

    fresh_signin = client.post("/auth/signin", json={"email": "frank@example.com", "password": pw})
    assert fresh_signin.status_code == 200
    fresh_token = fresh_signin.json()["token"]

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {fresh_token}"})
    assert check.status_code == 200
