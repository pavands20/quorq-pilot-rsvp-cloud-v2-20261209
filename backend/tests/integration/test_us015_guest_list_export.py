"""Guest list CSV export integration tests (US-015): AC-037, AC-038.

Each case signs up an organiser through /auth/signup (the pattern already used by the
US-005/US-006/US-008/US-009/US-012/US-014 tests), creates an event through POST /events and
adds guests through the guest-facing POST /public/events/{token}/rsvps, then downloads the
CSV through GET /events/{id}/rsvps.csv.

The test cases' preconditions name exact answer times (e.g. "2026-11-30 10:15" for Luis).
POST /public/events/{token}/rsvps always stamps `answeredAt` with the current time and the
API spec gives no way to set it, so those exact times cannot be made through the API; the
tests submit the RSVPs in the case's order and only check that an answer time is present
in each row, rather than its exact value. This is reported as a risk.

The CSV's exact header names are not fixed by the API spec, so the tests find each column
by what it contains (a header naming "email" for the email column, and so on) rather than
assuming literal header text, and otherwise check the case's expected values cell by cell.
"""

import csv
import io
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


def _rsvp(client: TestClient, public_token: str, **payload: object):
    response = client.post(f"/public/events/{public_token}/rsvps", json=payload)
    assert response.status_code == 201, response.text
    return response


def _export_csv(client: TestClient, token: str, event_id: str):
    return client.get(
        f"/events/{event_id}/rsvps.csv",
        headers={"Authorization": f"Bearer {token}"},
    )


def _column(fieldnames: list[str], contains: str) -> str:
    """The actual header name that mentions `contains`, whatever casing/wording it uses."""
    for name in fieldnames:
        if contains in name.lower().replace("_", "").replace(" ", ""):
            return name
    raise AssertionError(f"no column containing {contains!r} in header {fieldnames}")


def _rows_by_email(csv_text: str) -> tuple[dict[str, dict[str, str]], list[str]]:
    """The CSV's data rows keyed by email, and its header's field names."""
    reader = csv.DictReader(io.StringIO(csv_text))
    fieldnames = reader.fieldnames or []
    email_col = _column(fieldnames, "email")
    rows = {row[email_col]: row for row in reader}
    return rows, fieldnames


def test_tc136_export_csv_for_own_event_with_responses(client: TestClient) -> None:
    priya_token, _pw = _signup(client, "priya-tc136@example.com")
    event = _create_event(client, priya_token, title="Annual Meetup")
    event_id = event["id"]
    public_token = event["publicToken"]

    _rsvp(
        client,
        public_token,
        name="Luis",
        email="luis@example.com",
        response="yes",
        extraGuests=2,
    )
    _rsvp(client, public_token, name="Ana", email="ana@example.com", response="no")
    _rsvp(
        client,
        public_token,
        name="Sam",
        email="sam@example.com",
        response="maybe",
        extraGuests=1,
    )

    export = _export_csv(client, priya_token, event_id)
    assert export.status_code == 200, export.text

    rows, fieldnames = _rows_by_email(export.text)
    assert set(rows) == {"luis@example.com", "ana@example.com", "sam@example.com"}

    name_col = _column(fieldnames, "name")
    response_col = _column(fieldnames, "response")
    extra_col = _column(fieldnames, "extra")
    answered_col = _column(fieldnames, "answer")

    luis = rows["luis@example.com"]
    assert luis[name_col] == "Luis"
    assert luis[response_col].lower() == "yes"
    assert luis[extra_col] == "2"
    assert luis[answered_col]

    ana = rows["ana@example.com"]
    assert ana[name_col] == "Ana"
    assert ana[response_col].lower() == "no"
    assert ana[extra_col] == "0"
    assert ana[answered_col]

    sam = rows["sam@example.com"]
    assert sam[name_col] == "Sam"
    assert sam[response_col].lower() == "maybe"
    assert sam[extra_col] == "1"
    assert sam[answered_col]


def test_tc138_export_csv_for_event_with_no_responses(client: TestClient) -> None:
    priya_token, _pw = _signup(client, "priya-tc138@example.com")
    event = _create_event(client, priya_token, title="Quiet Picnic")
    event_id = event["id"]

    export = _export_csv(client, priya_token, event_id)
    assert export.status_code == 200, export.text

    reader = csv.DictReader(io.StringIO(export.text))
    fieldnames = reader.fieldnames or []
    assert _column(fieldnames, "name")
    assert _column(fieldnames, "email")
    assert _column(fieldnames, "response")
    assert _column(fieldnames, "extra")
    assert _column(fieldnames, "answer")
    assert list(reader) == []


def test_tc139_csv_for_one_event_excludes_guests_from_the_organisers_other_events(
    client: TestClient,
) -> None:
    priya_token, _pw = _signup(client, "priya-tc139@example.com")
    annual_meetup = _create_event(client, priya_token, title="Annual Meetup")
    _rsvp(
        client,
        annual_meetup["publicToken"],
        name="Luis",
        email="luis@example.com",
        response="yes",
        extraGuests=2,
    )
    _rsvp(
        client,
        annual_meetup["publicToken"],
        name="Ana",
        email="ana@example.com",
        response="no",
    )
    _rsvp(
        client,
        annual_meetup["publicToken"],
        name="Sam",
        email="sam@example.com",
        response="maybe",
        extraGuests=1,
    )

    workshop = _create_event(client, priya_token, title="Workshop")
    workshop_id = workshop["id"]
    _rsvp(
        client,
        workshop["publicToken"],
        name="Tom",
        email="tom@example.com",
        response="yes",
    )

    export = _export_csv(client, priya_token, workshop_id)
    assert export.status_code == 200, export.text

    rows, fieldnames = _rows_by_email(export.text)
    assert set(rows) == {"tom@example.com"}

    name_col = _column(fieldnames, "name")
    response_col = _column(fieldnames, "response")
    extra_col = _column(fieldnames, "extra")
    answered_col = _column(fieldnames, "answer")

    tom = rows["tom@example.com"]
    assert tom[name_col] == "Tom"
    assert tom[response_col].lower() == "yes"
    assert tom[extra_col] == "0"
    assert tom[answered_col]

    lowered = export.text.lower()
    assert "luis" not in lowered
    assert "ana@example.com" not in lowered
    assert "sam@example.com" not in lowered


def test_tc140_export_of_another_organisers_event_is_refused(client: TestClient) -> None:
    diego_token, _pw = _signup(client, "diego-tc140@example.com")
    diego_event = _create_event(client, diego_token, title="Diego's Party")
    event_id = diego_event["id"]
    _rsvp(
        client,
        diego_event["publicToken"],
        name="Mia",
        email="mia@example.com",
        response="yes",
        extraGuests=1,
    )

    priya_token, _pw2 = _signup(client, "priya-tc140@example.com")

    export = _export_csv(client, priya_token, event_id)

    assert export.status_code in (403, 404), export.text
    lowered = export.text.lower()
    assert "mia" not in lowered
    assert "mia@example.com" not in lowered
