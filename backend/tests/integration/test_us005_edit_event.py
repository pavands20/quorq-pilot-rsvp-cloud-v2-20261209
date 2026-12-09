"""Edit own event integration tests (US-005): AC-012, AC-013.

Each case signs in one or two organisers through /auth/signup (the pattern already used
by US-003's protected-page tests) and calls the events endpoints directly. Field names
and ranges come from the API spec (EventUpdateRequest / EventResponse): title,
description, location, date, time, timezone, capacity.

TC-048 and TC-056 also call endpoints that are not yet in the API spec
(`GET /public/events/{token}`, `GET /events/{id}/rsvps`, `GET /events/{id}/rsvps.csv`):
they belong to the public-page and guest-list stories, not this one. The cases are
written as given; until those routes exist they will fail with 404, which is reported as
a risk, not softened into a different expectation.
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
        "title": "Spring Launch",
        "description": "Join us for our spring product launch",
        "location": "123 Main St, Springfield",
        "date": "2027-03-15",
        "time": "10:00",
        "timezone": "America/New_York",
        "capacity": 50,
    }
    payload.update(overrides)
    response = client.post("/events", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 201, response.text
    return response.json()


def test_tc048_edit_own_event_with_valid_changes_saves_and_shows_on_public_page(
    client: TestClient,
) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    patch = client.patch(
        f"/events/{event_id}",
        json={
            "title": "Spring Launch Updated",
            "description": "Join us for our updated spring product launch",
            "location": "456 Oak Ave, Springfield",
            "date": "2027-03-20",
            "time": "11:00",
            "capacity": 75,
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )

    assert patch.status_code == 200, patch.text
    updated = patch.json()
    assert updated["title"] == "Spring Launch Updated"
    assert updated["description"] == "Join us for our updated spring product launch"
    assert updated["location"] == "456 Oak Ave, Springfield"
    assert updated["date"] == "2027-03-20"
    assert updated["time"] == "11:00"
    assert updated["capacity"] == 75

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {alice_token}"})
    assert check.status_code == 200, check.text
    stored = check.json()
    assert stored["title"] == "Spring Launch Updated"
    assert stored["description"] == "Join us for our updated spring product launch"
    assert stored["location"] == "456 Oak Ave, Springfield"
    assert stored["date"] == "2027-03-20"
    assert stored["time"] == "11:00"
    assert stored["capacity"] == 75

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    public_body = public.json()
    assert public_body["title"] == "Spring Launch Updated"
    assert public_body["description"] == "Join us for our updated spring product launch"
    assert public_body["location"] == "456 Oak Ave, Springfield"
    assert public_body["date"] == "2027-03-20"
    assert public_body["time"] == "11:00"


def test_tc049_edit_own_event_with_invalid_capacity_is_refused(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]

    patch = client.patch(
        f"/events/{event_id}",
        json={"capacity": 0},
        headers={"Authorization": f"Bearer {alice_token}"},
    )

    assert patch.status_code in (400, 422)
    assert "capacity" in patch.text.lower()

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {alice_token}"})
    assert check.status_code == 200, check.text
    assert check.json()["capacity"] == 50


def test_tc052_viewing_another_organisers_event_for_edit_is_refused(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]

    bob_token, _pw = _signup(client, "bob@example.com")

    response = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {bob_token}"})

    assert response.status_code in (403, 404)
    assert "Spring Launch" not in response.text


def test_tc053_editing_another_organisers_event_is_refused(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]

    bob_token, _pw = _signup(client, "bob@example.com")

    patch = client.patch(
        f"/events/{event_id}",
        json={"title": "Hacked Title"},
        headers={"Authorization": f"Bearer {bob_token}"},
    )

    assert patch.status_code in (403, 404)

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {alice_token}"})
    assert check.status_code == 200, check.text
    assert check.json()["title"] == "Spring Launch"


def test_tc055_fetching_another_organisers_guest_list_is_refused(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]

    bob_token, _pw = _signup(client, "bob@example.com")

    response = client.get(
        f"/events/{event_id}/rsvps", headers={"Authorization": f"Bearer {bob_token}"}
    )

    assert response.status_code in (403, 404)
    assert "luis" not in response.text.lower()


def test_tc056_deleting_another_organisers_event_is_refused(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]
    public_token = event["publicToken"]

    bob_token, _pw = _signup(client, "bob@example.com")

    delete = client.delete(f"/events/{event_id}", headers={"Authorization": f"Bearer {bob_token}"})

    assert delete.status_code in (403, 404)

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {alice_token}"})
    assert check.status_code == 200, check.text
    assert check.json()["title"] == "Spring Launch"

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text


def test_tc057_exporting_another_organisers_guest_list_as_csv_is_refused(
    client: TestClient,
) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token)
    event_id = event["id"]

    bob_token, _pw = _signup(client, "bob@example.com")

    response = client.get(
        f"/events/{event_id}/rsvps.csv", headers={"Authorization": f"Bearer {bob_token}"}
    )

    assert response.status_code in (403, 404)
    assert "luis" not in response.text.lower()
