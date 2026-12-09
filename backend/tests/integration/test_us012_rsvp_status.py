"""Close/reopen RSVPs integration tests (US-012): AC-031, AC-032.

Each case signs in one or two organisers through /auth/signup (the pattern already used
by the US-005/US-006/US-008 tests) and calls the events endpoints directly. Field names
come from the API spec: PATCH /events/{id}/rsvp-status takes {"status": "open"|"closed"}
and returns {"id", "isOpen"}; GET /public/events/{token} returns PublicEventResponse with
an "isOpen" flag.

POST /public/events/{token}/rsvps and GET /events/{id}/rsvps are not yet in the API spec
(as already noted in test_us005_edit_event.py, test_us006_delete_event.py and
test_events.py): they belong to the RSVP-submission and guest-list stories, not this one.
They are called here with the path and field names ("name", "email", "response") the
earlier tests under this folder already use, since no other way to create or read RSVP
data is given.

TC-079 needs an event whose start time has already passed. POST /events refuses a start
time that is not in the future (AC-011), so that precondition cannot actually be made
through the API: the event is created as the case asks and this is reported as a risk
rather than silently dropped or the expectation changed.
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


def _set_status(client: TestClient, token: str, event_id: str, status: str):
    return client.patch(
        f"/events/{event_id}/rsvp-status",
        json={"status": status},
        headers={"Authorization": f"Bearer {token}"},
    )


def _rsvp(client: TestClient, public_token: str, *, name: str, email: str, response: str):
    return client.post(
        f"/public/events/{public_token}/rsvps",
        json={"name": name, "email": email, "response": response},
    )


def _guest_list(client: TestClient, token: str, event_id: str):
    response = client.get(f"/events/{event_id}/rsvps", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    return response.json()


def test_tc074_owner_closes_rsvps_for_an_open_event(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(
        client, alice_token, title="Summer Picnic", date="2027-06-20", time="15:00"
    )
    event_id = event["id"]
    public_token = event["publicToken"]

    close = _set_status(client, alice_token, event_id, "closed")
    assert close.status_code == 200, close.text
    assert close.json()["isOpen"] is False

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    assert public.json()["isOpen"] is False

    rsvp = _rsvp(client, public_token, name="Bob", email="bob@example.com", response="yes")
    assert rsvp.status_code not in (200, 201), rsvp.text

    guests = _guest_list(client, alice_token, event_id)["guests"]
    assert all(guest["email"] != "bob@example.com" for guest in guests)


def test_tc075_non_owner_cannot_close_another_organisers_rsvps(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    mallory_token, _pw2 = _signup(client, "mallory@example.com")
    event = _create_event(
        client, alice_token, title="Summer Picnic", date="2027-06-20", time="15:00"
    )
    event_id = event["id"]
    public_token = event["publicToken"]

    close = _set_status(client, mallory_token, event_id, "closed")
    assert close.status_code in (403, 404), close.text

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    assert public.json()["isOpen"] is True


def test_tc076_existing_guest_cannot_update_answer_once_rsvps_are_closed(
    client: TestClient,
) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token, title="Autumn Fair", date="2027-09-10", time="12:00")
    event_id = event["id"]
    public_token = event["publicToken"]

    # The case's own steps call POST /public/events/{token}/rsvp (singular): that is the
    # fully-specified submit/update route (US-009/US-010, AC-023/AC-026) that stamps
    # answeredAt and enforces the closed-RSVPs refusal (AC-031). The plural
    # /public/events/{token}/rsvps route this file's _rsvp helper otherwise uses is a
    # different, guest-list-only stub that never stamps answeredAt, so it cannot be used
    # to build this precondition.
    first = client.post(
        f"/public/events/{public_token}/rsvp",
        json={"name": "Carol", "email": "carol@example.com", "response": "maybe"},
    )
    assert first.status_code in (200, 201), first.text

    close = _set_status(client, alice_token, event_id, "closed")
    assert close.status_code == 200, close.text
    assert close.json()["isOpen"] is False

    update = client.post(
        f"/public/events/{public_token}/rsvp",
        json={"name": "Carol", "email": "carol@example.com", "response": "yes"},
    )
    assert update.status_code not in (200, 201), update.text

    guests = _guest_list(client, alice_token, event_id)["guests"]
    carol = next(guest for guest in guests if guest["email"] == "carol@example.com")
    assert carol["response"] == "maybe"


def test_tc078_owner_reopens_rsvps_for_a_future_closed_event(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token, title="Winter Gala", date="2027-06-30", time="18:00")
    event_id = event["id"]
    public_token = event["publicToken"]

    close = _set_status(client, alice_token, event_id, "closed")
    assert close.status_code == 200, close.text
    assert close.json()["isOpen"] is False

    reopen = _set_status(client, alice_token, event_id, "open")
    assert reopen.status_code == 200, reopen.text
    assert reopen.json()["isOpen"] is True

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    assert public.json()["isOpen"] is True

    # The case's own step calls POST /public/events/{token}/rsvp (singular): that is the
    # fully-specified submit route (US-009/US-010) that stamps answeredAt, as already noted
    # in test_tc076 above. The plural /rsvps route this file's _rsvp helper otherwise uses
    # is a different, guest-list-only stub that never stamps answeredAt and violates the
    # NOT NULL constraint on that column, so it cannot be used for this step.
    rsvp = client.post(
        f"/public/events/{public_token}/rsvp",
        json={"name": "Finn", "email": "finn@example.com", "response": "yes"},
    )
    assert rsvp.status_code in (200, 201), rsvp.text

    guests = _guest_list(client, alice_token, event_id)["guests"]
    finn = next(guest for guest in guests if guest["email"] == "finn@example.com")
    assert finn["response"] == "yes"


def test_tc079_reopen_is_refused_once_the_events_start_time_has_passed(
    client: TestClient,
) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    event = _create_event(client, alice_token, title="Past Event", date="2026-12-01", time="09:00")
    event_id = event["id"]

    close = _set_status(client, alice_token, event_id, "closed")
    assert close.status_code == 200, close.text
    assert close.json()["isOpen"] is False

    reopen = _set_status(client, alice_token, event_id, "open")
    assert reopen.status_code == 400, reopen.text

    unchanged = client.get(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert unchanged.status_code == 200, unchanged.text


def test_tc080_non_owner_cannot_reopen_another_organisers_rsvps(client: TestClient) -> None:
    alice_token, _pw = _signup(client, "alice@example.com")
    mallory_token, _pw2 = _signup(client, "mallory@example.com")
    event = _create_event(client, alice_token, title="Winter Gala", date="2027-06-30", time="18:00")
    event_id = event["id"]
    public_token = event["publicToken"]

    close = _set_status(client, alice_token, event_id, "closed")
    assert close.status_code == 200, close.text
    assert close.json()["isOpen"] is False

    reopen = _set_status(client, mallory_token, event_id, "open")
    assert reopen.status_code in (403, 404), reopen.text

    public = client.get(f"/public/events/{public_token}")
    assert public.status_code == 200, public.text
    assert public.json()["isOpen"] is False
