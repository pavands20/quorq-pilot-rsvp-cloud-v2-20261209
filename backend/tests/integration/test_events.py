"""Event creation integration tests (US-004): AC-009, AC-010, AC-011.

Each case calls POST /events as a signed-in organiser (the `auth_client` fixture: a
fresh normal user, already signed in). The exact field names and ranges come from the
API spec (EventCreateRequest): title, description, location, date, time, timezone,
capacity.
"""

from __future__ import annotations

import secrets
from typing import Any

from fastapi.testclient import TestClient

_LINK_KEYS = ("publicLink", "link", "publicUrl", "publicToken", "token", "slug", "url")


def _signup(client: TestClient, email: str) -> tuple[str, str]:
    """A fresh organiser, created through sign-up: its session token and password."""
    pw = secrets.token_urlsafe(16)
    response = client.post("/auth/signup", json={"email": email, "password": pw})
    assert response.status_code == 201, response.text
    return response.json()["token"], pw


def _create_event(client: TestClient, token: str, **overrides: object) -> dict[str, Any]:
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


def _public_link(body: dict[str, Any]) -> str:
    """The public link token/url from a create-event response, whatever field it is under."""
    for key in _LINK_KEYS:
        value = body.get(key)
        if value:
            return str(value)
    raise AssertionError(f"No public link field found in response body: {body}")


def _payload(
    *,
    title: str = "Annual Charity Gala",
    description: str | None = "A night of fundraising and fun",
    location: str = "123 Main St, Springfield",
    date: str = "2026-12-20",
    time: str = "18:00",
    timezone: str = "America/New_York",
    capacity: int | float | None = 100,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "title": title,
        "location": location,
        "date": date,
        "time": time,
        "timezone": timezone,
    }
    if description is not None:
        body["description"] = description
    if capacity is not None:
        body["capacity"] = capacity
    return body


def test_tc029_create_event_with_valid_details_succeeds_and_returns_a_public_link(
    auth_client: TestClient,
) -> None:
    response = auth_client.post("/events", json=_payload())

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["title"] == "Annual Charity Gala"
    assert body["description"] == "A night of fundraising and fun"
    assert body["location"] == "123 Main St, Springfield"
    assert body["capacity"] == 100
    link = _public_link(body)
    assert len(link) >= 8


def test_tc031_two_events_with_same_details_get_different_public_links(
    auth_client: TestClient,
) -> None:
    payload = _payload(
        title="Book Club Meeting",
        description=None,
        location="10 Library Lane",
        date="2027-02-05",
        time="17:00",
        capacity=20,
    )

    first = auth_client.post("/events", json=payload)
    second = auth_client.post("/events", json=payload)

    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text
    first_link = _public_link(first.json())
    second_link = _public_link(second.json())
    assert first_link != second_link


def test_tc032_public_links_across_multiple_events_are_not_sequential_or_guessable(
    auth_client: TestClient,
) -> None:
    sessions = [
        ("Session A", "1 First St", "2027-03-01"),
        ("Session B", "2 Second St", "2027-03-02"),
        ("Session C", "3 Third St", "2027-03-03"),
    ]
    links: list[str] = []
    for title, location, date in sessions:
        response = auth_client.post(
            "/events",
            json=_payload(
                title=title,
                description=None,
                location=location,
                date=date,
                time="09:00",
                capacity=20,
            ),
        )
        assert response.status_code == 201, response.text
        links.append(_public_link(response.json()))

    # Unique, long and with no obvious sequential or title-derived pattern.
    assert len(set(links)) == len(links)
    for link in links:
        assert len(link) >= 8
        assert "session" not in link.lower()
    # Not simple increments of one another (e.g. "abc1", "abc2", "abc3").
    assert not (links[0][:-1] == links[1][:-1] == links[2][:-1])


def test_tc033_create_event_with_a_valid_whole_number_capacity(auth_client: TestClient) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Team Offsite",
            description=None,
            location="7 Harbor Road",
            date="2027-03-10",
            time="09:00",
            capacity=1000,
        ),
    )

    assert response.status_code == 201, response.text
    assert response.json()["capacity"] == 1000


def test_tc034_create_event_with_capacity_below_the_minimum_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Workshop Session",
            description=None,
            location="22 Oak Street",
            date="2027-04-01",
            time="14:00",
            capacity=0,
        ),
    )

    assert response.status_code in (400, 422)
    assert "capacity" in response.text.lower()


def test_tc035_create_event_with_capacity_above_the_maximum_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Conference Day",
            description=None,
            location="300 Expo Blvd",
            date="2027-05-02",
            time="10:00",
            capacity=1001,
        ),
    )

    assert response.status_code in (400, 422)
    assert "capacity" in response.text.lower()


def test_tc036_create_event_with_a_non_whole_number_capacity_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Cooking Class",
            description=None,
            location="88 Market Street",
            date="2027-06-03",
            time="16:00",
            capacity=10.5,
        ),
    )

    assert response.status_code in (400, 422)
    assert "capacity" in response.text.lower()


def test_tc038_create_event_with_capacity_left_empty_is_accepted_as_unlimited(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Neighborhood Picnic",
            description=None,
            location="Central Park Field 3",
            date="2027-08-09",
            time="12:00",
            capacity=None,
        ),
    )

    assert response.status_code == 201, response.text
    assert response.json().get("capacity") is None


def test_tc039_create_event_with_a_start_time_in_the_past_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="New Year Kickoff",
            description=None,
            location="Town Square",
            date="2020-01-01",
            time="10:00",
            capacity=30,
        ),
    )

    assert response.status_code in (400, 422)
    text = response.text.lower()
    assert "date" in text or "time" in text


def test_tc040_create_event_with_a_title_exceeding_the_length_limit_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="A" * 125,
            description=None,
            location="1 Festival Road",
            date="2027-09-11",
            time="15:00",
            capacity=40,
        ),
    )

    assert response.status_code in (400, 422)
    assert "title" in response.text.lower()


def test_tc041_create_event_with_a_description_exceeding_the_length_limit_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Charity Bake Sale",
            description="B" * 2005,
            location="9 Baker Street",
            date="2027-10-14",
            time="13:00",
            capacity=50,
        ),
    )

    assert response.status_code in (400, 422)
    assert "description" in response.text.lower()


def test_tc042_create_event_with_a_location_exceeding_the_length_limit_is_refused(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/events",
        json=_payload(
            title="Street Fair",
            description=None,
            location="C" * 205,
            date="2027-10-16",
            time="10:00",
            capacity=70,
        ),
    )

    assert response.status_code in (400, 422)
    assert "location" in response.text.lower()


def test_tc043_create_event_with_a_required_field_missing_is_refused(
    auth_client: TestClient,
) -> None:
    payload = _payload(
        title="Charity Run",
        description=None,
        date="2027-10-20",
        time="08:00",
        capacity=200,
    )
    del payload["location"]

    response = auth_client.post("/events", json=payload)

    assert response.status_code in (400, 422)
    assert "location" in response.text.lower()


def test_tc044_create_event_with_the_required_title_field_missing_is_refused(
    auth_client: TestClient,
) -> None:
    payload = _payload(
        description=None,
        location="14 Harvest Lane",
        date="2027-10-22",
        time="09:00",
        capacity=80,
    )
    del payload["title"]

    response = auth_client.post("/events", json=payload)

    assert response.status_code in (400, 422)
    assert "title" in response.text.lower()


def test_tc045_create_event_with_the_required_date_time_field_missing_is_refused(
    auth_client: TestClient,
) -> None:
    payload = _payload(
        title="Harvest Festival",
        description=None,
        location="30 Orchard Road",
        capacity=90,
    )
    del payload["date"]
    del payload["time"]

    response = auth_client.post("/events", json=payload)

    assert response.status_code in (400, 422)
    text = response.text.lower()
    assert "date" in text or "time" in text


# --- Events list integration tests (US-007): AC-017, AC-018. --------------------------
#
# Each case signs in one or two organisers through /auth/signup (the pattern already used
# by US-005's and US-006's tests) and calls GET /events directly, with the exact field
# names from the API spec (EventSummary: id, title, date, time, timezone, yesCount,
# noCount, maybeCount).
#
# TC-083 needs an event ("Past Picnic") whose date is already in the past. The only way
# given to make data is through the API, and POST /events refuses a start time in the
# past (AC-011, enforced by the US-004 tests above): that precondition cannot actually be
# created this way, so the event is created as the case asks and this is reported as a
# risk rather than silently dropped or the expectation changed.
#
# TC-091 and TC-092 call GET /events/{id}/rsvps and GET /events/{id}/rsvps.csv, which are
# not yet in the API spec (as already noted in test_us005_edit_event.py and
# test_us006_delete_event.py): they belong to the guest-list story, not this one. The
# cases are written as given; until those routes exist they will fail, which is reported
# as a risk, not softened into a different expectation.


def _rsvp(client: TestClient, public_token: str, *, name: str, email: str, response: str) -> None:
    """One guest's answer on an event's public RSVP page."""
    result = client.post(
        f"/public/events/{public_token}/rsvps",
        json={"name": name, "email": email, "response": response},
    )
    assert result.status_code in (200, 201), result.text


def _add_rsvps(client: TestClient, public_token: str, *, yes: int, no: int, maybe: int) -> None:
    for i in range(yes):
        _rsvp(
            client, public_token, name=f"Yes Guest {i}", email=f"yes{i}@example.com", response="yes"
        )
    for i in range(no):
        _rsvp(client, public_token, name=f"No Guest {i}", email=f"no{i}@example.com", response="no")
    for i in range(maybe):
        _rsvp(
            client,
            public_token,
            name=f"Maybe Guest {i}",
            email=f"maybe{i}@example.com",
            response="maybe",
        )


def test_tc083_list_own_events_sorted_upcoming_first_then_past_with_counts(
    client: TestClient,
) -> None:
    maria_token, _pw = _signup(client, "maria@example.com")

    past_picnic = _create_event(
        client, maria_token, title="Past Picnic", date="2026-01-10", time="10:00"
    )
    spring_gala = _create_event(
        client, maria_token, title="Spring Gala", date="2027-03-15", time="18:00"
    )
    summer_bbq = _create_event(
        client, maria_token, title="Summer BBQ", date="2027-06-01", time="12:00"
    )

    _add_rsvps(client, past_picnic["publicToken"], yes=5, no=2, maybe=1)
    _add_rsvps(client, spring_gala["publicToken"], yes=3, no=1, maybe=2)
    _add_rsvps(client, summer_bbq["publicToken"], yes=0, no=0, maybe=0)

    response = client.get("/events", headers={"Authorization": f"Bearer {maria_token}"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert [event["title"] for event in body] == ["Spring Gala", "Summer BBQ", "Past Picnic"]

    by_title = {event["title"]: event for event in body}

    gala = by_title["Spring Gala"]
    assert gala["date"] == "2027-03-15"
    assert gala["yesCount"] == 3
    assert gala["noCount"] == 1
    assert gala["maybeCount"] == 2

    bbq = by_title["Summer BBQ"]
    assert bbq["date"] == "2027-06-01"
    assert bbq["yesCount"] == 0
    assert bbq["noCount"] == 0
    assert bbq["maybeCount"] == 0

    picnic = by_title["Past Picnic"]
    assert picnic["date"] == "2026-01-10"
    assert picnic["yesCount"] == 5
    assert picnic["noCount"] == 2
    assert picnic["maybeCount"] == 1


def test_tc085_events_list_is_empty_for_an_organiser_with_no_events(client: TestClient) -> None:
    noah_token, _pw = _signup(client, "noah@example.com")

    response = client.get("/events", headers={"Authorization": f"Bearer {noah_token}"})

    assert response.status_code == 200, response.text
    assert response.json() == []


def test_tc086_another_organisers_events_never_appear_in_my_list(client: TestClient) -> None:
    maria_token, _pw = _signup(client, "maria@example.com")
    noah_token, _pw2 = _signup(client, "noah@example.com")

    _create_event(client, maria_token, title="Spring Gala", date="2027-03-15", time="18:00")
    _create_event(client, noah_token, title="Noah's Launch", date="2027-04-20", time="09:00")

    response = client.get("/events", headers={"Authorization": f"Bearer {maria_token}"})

    assert response.status_code == 200, response.text
    titles = [event["title"] for event in response.json()]
    assert titles == ["Spring Gala"]
    assert "Noah's Launch" not in titles


def test_tc088_viewing_another_organisers_event_by_id_is_refused(client: TestClient) -> None:
    noah_token, _pw = _signup(client, "noah@example.com")
    event = _create_event(
        client, noah_token, title="Noah's Launch", date="2027-04-20", time="09:00"
    )
    event_id = event["id"]

    maria_token, _pw2 = _signup(client, "maria@example.com")

    response = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {maria_token}"})

    assert response.status_code in (403, 404)
    assert "Noah's Launch" not in response.text


def test_tc089_editing_another_organisers_event_is_refused(client: TestClient) -> None:
    noah_token, _pw = _signup(client, "noah@example.com")
    event = _create_event(
        client, noah_token, title="Noah's Launch", date="2027-04-20", time="09:00"
    )
    event_id = event["id"]

    maria_token, _pw2 = _signup(client, "maria@example.com")

    patch = client.patch(
        f"/events/{event_id}",
        json={"title": "Hijacked Title"},
        headers={"Authorization": f"Bearer {maria_token}"},
    )

    assert patch.status_code in (403, 404)

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {noah_token}"})
    assert check.status_code == 200, check.text
    assert check.json()["title"] == "Noah's Launch"


def test_tc090_deleting_another_organisers_event_is_refused(client: TestClient) -> None:
    noah_token, _pw = _signup(client, "noah@example.com")
    event = _create_event(
        client, noah_token, title="Noah's Launch", date="2027-04-20", time="09:00"
    )
    event_id = event["id"]

    maria_token, _pw2 = _signup(client, "maria@example.com")

    delete = client.delete(
        f"/events/{event_id}", headers={"Authorization": f"Bearer {maria_token}"}
    )

    assert delete.status_code in (403, 404)

    check = client.get(f"/events/{event_id}", headers={"Authorization": f"Bearer {noah_token}"})
    assert check.status_code == 200, check.text
    assert check.json()["title"] == "Noah's Launch"


def test_tc091_viewing_another_organisers_guest_list_is_refused(client: TestClient) -> None:
    noah_token, _pw = _signup(client, "noah@example.com")
    event = _create_event(
        client, noah_token, title="Noah's Launch", date="2027-04-20", time="09:00"
    )
    event_id = event["id"]
    _rsvp(client, event["publicToken"], name="Luis", email="luis@example.com", response="yes")

    maria_token, _pw2 = _signup(client, "maria@example.com")

    response = client.get(
        f"/events/{event_id}/rsvps", headers={"Authorization": f"Bearer {maria_token}"}
    )

    assert response.status_code in (403, 404)
    assert "luis" not in response.text.lower()


def test_tc092_exporting_another_organisers_guest_list_csv_is_refused(client: TestClient) -> None:
    noah_token, _pw = _signup(client, "noah@example.com")
    event = _create_event(
        client, noah_token, title="Noah's Launch", date="2027-04-20", time="09:00"
    )
    event_id = event["id"]
    _rsvp(client, event["publicToken"], name="Luis", email="luis@example.com", response="yes")

    maria_token, _pw2 = _signup(client, "maria@example.com")

    response = client.get(
        f"/events/{event_id}/rsvps.csv", headers={"Authorization": f"Bearer {maria_token}"}
    )

    assert response.status_code in (403, 404)
    assert "luis" not in response.text.lower()
