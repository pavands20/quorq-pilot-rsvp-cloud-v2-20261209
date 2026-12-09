"""Unit tests for POST /auth/signup's logic (US-001).

Exercises the route's validation helper and database logic directly, without going
through the HTTP layer (that is the Test Writer's integration tests).
"""

import secrets
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import ORGANISER_ROLE, find_user, verify_password
from app.errors import (
    SIGNUP_EMAIL_ALREADY_REGISTERED,
    SIGNUP_INVALID_EMAIL,
    SIGNUP_PASSWORD_TOO_SHORT,
)
from app.routers.auth import signup, validate_signup
from app.schemas import SignupRequest


def _email() -> str:
    return f"unit-{uuid4().hex[:12]}@example.com"


def test_ac001_valid_signup_passes_validation() -> None:
    validate_signup(_email(), secrets.token_urlsafe(12))


def test_ac002_rejects_a_password_shorter_than_8_characters() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_signup(_email(), "Pw12345")

    assert excinfo.value.status_code == SIGNUP_PASSWORD_TOO_SHORT[0]


def test_ac002_rejects_an_invalid_email_format() -> None:
    with pytest.raises(HTTPException) as excinfo:
        validate_signup("not-an-email", secrets.token_urlsafe(12))

    assert excinfo.value.status_code == SIGNUP_INVALID_EMAIL[0]


def test_ac001_signup_creates_an_organiser_with_a_hashed_password(db_session: Session) -> None:
    email = _email()
    pw = secrets.token_urlsafe(12)

    result = signup(SignupRequest(email=email, password=pw), db_session)

    assert result.id
    assert result.token
    user = find_user(db_session, email)
    assert user is not None
    assert user.role == ORGANISER_ROLE
    assert user.password_hash != pw
    assert verify_password(pw, user.password_hash)


def test_ac003_signup_refuses_an_already_registered_email(db_session: Session) -> None:
    email = _email()
    signup(SignupRequest(email=email, password=secrets.token_urlsafe(12)), db_session)

    with pytest.raises(HTTPException) as excinfo:
        signup(SignupRequest(email=email, password=secrets.token_urlsafe(12)), db_session)

    assert excinfo.value.status_code == SIGNUP_EMAIL_ALREADY_REGISTERED[0]
