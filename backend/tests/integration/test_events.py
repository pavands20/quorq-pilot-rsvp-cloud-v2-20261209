"""Event creation integration tests (US-004): AC-009, AC-010, AC-011.

Each case calls POST /events as a signed-in organiser (the `auth_client` fixture: a
fresh normal user, already signed in). The exact field names and ranges come from the
API spec (EventCreateRequest): title, description, location, date, time, timezone,
capacity.
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

_LINK_KEYS = ("publicLink", "link", "publicUrl", "publicToken", "token", "slug", "url")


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
