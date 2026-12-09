"""Delete own event integration tests (US-006): AC-014, AC-015, AC-016.

Each case signs in one or two organisers through /auth/signup (the pattern already used
by US-005's edit-event tests) and calls the events endpoints directly. Field names come
from the API spec (EventCreateRequest / EventResponse): title, description, location,
date, time, timezone, capacity, publicToken. DELETE /events/{id} returns 204 on success
and 404 when the event cannot be found or is not owned by the caller.

TC-060, TC-062 and TC-063 also call endpoints that are not yet in the API spec
(`GET /public/events/{token}`, `GET /events/{id}/rsvps`, `GET /events/{id}/rsvps.csv`):
they belong to the public-page and guest-list stories, not this one (as noted already in
test_us005_edit_event.py). The cases are written as given; until those routes exist they
will fail, which is reported as a risk, not softened into a different expectation.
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
        "title": "Team Offsite",
        "description": "A day away from the office",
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


def test_tc058_event_unaffected_until_an_explicit_confirmed_delete_call_is_made(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya@example.com")
    event = _create_event(client, priya_token, title="Team Offsite")
    event_id = event["id"]

    first = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"})
    assert first.status_code == 200, first.text
    assert first.json()["title"] == "Team Offsite"

    second = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"})
    assert second.status_code == 200, second.text
    assert second.json()["title"] == "Team Offsite"
    assert second.json() == first.json()


def test_tc060_confirmed_deletion_removes_event_rsvps_and_invalidates_the_public_link(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya@example.com")
    event = _create_event(client, priya_token, title="Product Launch")
    event_id = event["id"]
    public_token = event["publicToken"]

    client.post(
        f"/public/events/{public_token}/rsvps",
        json={"name": "Maria", "email": "maria@example.com", "response": "yes"},
    )
    client.post(
        f"/public/events/{public_token}/rsvps",
        json={"name": "Alex", "email": "alex@example.com", "response": "no"},
    )

    before = client.get(f"/public/events/{public_token}")
    assert before.status_code == 200, before.text
    assert before.json()["title"] == "Product Launch"

    delete = client.delete(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert delete.status_code in (200, 204), delete.text

    get_event = client.get(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert get_event.status_code == 404, get_event.text

    get_rsvps = client.get(
        f"/events/{event_id}/rsvps", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert get_rsvps.status_code == 404, get_rsvps.text

    public_after = client.get(f"/public/events/{public_token}")
    assert public_after.status_code == 404, public_after.text


def test_tc062_guest_list_download_is_unavailable_after_deletion(client: TestClient) -> None:
    priya_token, _pw = _signup(client, "priya@example.com")
    event = _create_event(client, priya_token, title="Product Launch")
    event_id = event["id"]

    delete = client.delete(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert delete.status_code in (200, 204), delete.text

    response = client.get(
        f"/events/{event_id}/rsvps.csv", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert response.status_code == 404, response.text


def test_tc063_deleting_an_already_deleted_event_is_refused_as_not_found(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya@example.com")
    event = _create_event(client, priya_token, title="Product Launch")
    event_id = event["id"]

    first_delete = client.delete(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert first_delete.status_code in (200, 204), first_delete.text

    second_delete = client.delete(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert second_delete.status_code == 404, second_delete.text


def test_tc064_deleting_another_organisers_event_is_refused(client: TestClient) -> None:
    priya_token, _pw = _signup(client, "priya@example.com")
    sam_token, _pw2 = _signup(client, "sam@example.com")
    event = _create_event(client, sam_token, title="Marketing Sync")
    event_id = event["id"]

    delete = client.delete(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert delete.status_code in (403, 404), delete.text

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {sam_token}"})
    assert check.status_code == 200, check.text
    assert check.json()["title"] == "Marketing Sync"
