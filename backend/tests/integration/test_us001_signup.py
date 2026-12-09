"""Sign-up endpoint integration tests (US-001): valid signup, invalid input, duplicate email."""

import json

from fastapi.testclient import TestClient


def test_tc011_successful_signup_creates_account_hides_password_signs_organiser_in(
    client: TestClient,
) -> None:
    email = "alice.organiser@example.com"
    pw = "SecurePass123"

    response = client.post("/auth/signup", json={"email": email, "password": pw})

    assert response.status_code == 201
    body = response.json()
    assert "id" in body
    assert "token" in body
    raw = json.dumps(body)
    assert pw not in raw
    assert "password" not in raw.lower()
    assert "hash" not in raw.lower()

    events_response = client.get("/events", headers={"Authorization": f"Bearer {body['token']}"})

    assert events_response.status_code == 200
    assert events_response.json() == []


def test_tc013_signup_refused_for_password_shorter_than_8_characters(
    client: TestClient,
) -> None:
    email = "dave.organiser@example.com"
    pw = "Pw12345"

    response = client.post("/auth/signup", json={"email": email, "password": pw})

    assert response.status_code == 400
    assert "password" in response.text.lower()
    assert "8" in response.text


def test_tc014_signup_refused_for_invalid_email_format(client: TestClient) -> None:
    email = "not-an-email"
    pw = "ValidPass123"

    response = client.post("/auth/signup", json={"email": email, "password": pw})

    assert response.status_code == 400
    assert "email" in response.text.lower()


def test_tc017_signup_refused_for_already_registered_email_original_account_untouched(
    client: TestClient,
) -> None:
    email = "carol.organiser@example.com"
    original_pw = "OriginalPass1"

    first = client.post("/auth/signup", json={"email": email, "password": original_pw})
    assert first.status_code == 201

    other_pw = "AnotherPass9"
    second = client.post("/auth/signup", json={"email": email, "password": other_pw})

    assert second.status_code == 409
    assert "already registered" in second.text.lower() or "email" in second.text.lower()

    signin = client.post("/auth/signin", json={"email": email, "password": original_pw})

    assert signin.status_code == 200
    assert "token" in signin.json()
