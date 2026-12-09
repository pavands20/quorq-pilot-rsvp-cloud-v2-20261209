"""Sign-in and sign-out integration tests (US-002): AC-004, AC-005, AC-006.

Calls POST /auth/signin and POST /auth/signout against the API directly. Each
organiser account used here is created through POST /auth/signup, which this
sprint's backend work also builds, so every test makes its own account instead of
relying on seeded data.
"""

import time
from uuid import uuid4

from fastapi.testclient import TestClient


def _new_organiser(client: TestClient) -> tuple[str, str]:
    """A fresh, registered organiser: email and password, created through sign-up."""
    email = f"alice-{uuid4().hex[:12]}@example.com"
    pw = "Password123"
    response = client.post("/auth/signup", json={"email": email, "password": pw})
    assert response.status_code == 201, response.text
    return email, pw


def test_tc001_sign_in_with_correct_credentials_starts_a_session(client: TestClient) -> None:
    email, pw = _new_organiser(client)

    signin = client.post("/auth/signin", json={"email": email, "password": pw})

    assert signin.status_code == 200
    token = signin.json()["token"]
    assert token

    events = client.get("/events", headers={"Authorization": f"Bearer {token}"})

    assert events.status_code == 200
    assert isinstance(events.json(), list)


def test_tc003_sign_in_refused_with_wrong_password(client: TestClient) -> None:
    email, _pw = _new_organiser(client)

    response = client.post("/auth/signin", json={"email": email, "password": "WrongPass1"})

    assert response.status_code == 401
    assert "token" not in response.json()


def test_tc004_sign_in_refused_with_unknown_email_gives_the_same_generic_error(
    client: TestClient,
) -> None:
    email, pw = _new_organiser(client)

    wrong_password = client.post("/auth/signin", json={"email": email, "password": "WrongPass1"})
    unknown_email = client.post(
        "/auth/signin", json={"email": "unknown@example.com", "password": pw}
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == wrong_password.status_code
    assert unknown_email.json() == wrong_password.json()
    assert "token" not in unknown_email.json()


def test_tc006_sign_in_refused_with_missing_password_names_the_problem(
    client: TestClient,
) -> None:
    email, _pw = _new_organiser(client)

    response = client.post("/auth/signin", json={"email": email, "password": ""})

    assert response.status_code == 400
    assert "password" in response.text.lower()
    assert "token" not in response.json()


def test_tc007_sign_out_revokes_the_session_so_organiser_data_is_no_longer_reachable(
    client: TestClient,
) -> None:
    email, pw = _new_organiser(client)

    signin = client.post("/auth/signin", json={"email": email, "password": pw})
    assert signin.status_code == 200
    token_a = signin.json()["token"]

    signout = client.post("/auth/signout", headers={"Authorization": f"Bearer {token_a}"})
    assert signout.status_code == 200

    events = client.get("/events", headers={"Authorization": f"Bearer {token_a}"})

    assert events.status_code == 401


def test_tc009_expired_session_can_no_longer_reach_organiser_data(
    client: TestClient, monkeypatch
) -> None:
    # shortcut: assumes the app reads SESSION_TTL_SECONDS per request to size new
    # sessions; if the backend names its TTL setting differently this will need to
    # change to match, but the case's expectation (expired token is refused) stays.
    monkeypatch.setenv("SESSION_TTL_SECONDS", "2")
    email, pw = _new_organiser(client)

    signin = client.post("/auth/signin", json={"email": email, "password": pw})
    assert signin.status_code == 200
    token_b = signin.json()["token"]

    time.sleep(3)

    events = client.get("/events", headers={"Authorization": f"Bearer {token_b}"})

    assert events.status_code == 401
