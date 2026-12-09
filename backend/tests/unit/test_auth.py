"""Unit tests for POST /auth/signup's and POST /auth/signin's and /signout's logic
(US-001, US-002).

Exercises the routes' validation helpers and database logic directly, without going
through the HTTP layer (that is the Test Writer's integration tests).
"""

import secrets
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import (
    ORGANISER_ROLE,
    ensure_user,
    find_user,
    find_valid_session,
    revoke_session,
    verify_password,
)
from app.errors import (
    SIGNIN_INVALID_CREDENTIALS,
    SIGNIN_PASSWORD_REQUIRED,
    SIGNUP_EMAIL_ALREADY_REGISTERED,
    SIGNUP_INVALID_EMAIL,
    SIGNUP_PASSWORD_TOO_SHORT,
)
from app.routers.auth import signin, signout, signup, validate_signup
from app.schemas import SignInRequest, SignupRequest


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
    first_pw = secrets.token_urlsafe(12)
    second_pw = secrets.token_urlsafe(12)
    signup(SignupRequest(email=email, password=first_pw), db_session)

    with pytest.raises(HTTPException) as excinfo:
        signup(SignupRequest(email=email, password=second_pw), db_session)

    assert excinfo.value.status_code == SIGNUP_EMAIL_ALREADY_REGISTERED[0]


def test_ac004_signin_with_correct_credentials_issues_a_working_session(
    db_session: Session,
) -> None:
    email = _email()
    pw = secrets.token_urlsafe(12)
    ensure_user(db_session, email=email, password=pw, role=ORGANISER_ROLE)
    db_session.commit()

    result = signin(SignInRequest(email=email, password=pw), db_session)

    assert result.token
    assert find_valid_session(db_session, result.token) is not None


def test_ac005_signin_refuses_a_wrong_password_and_an_unknown_email_identically(
    db_session: Session,
) -> None:
    email = _email()
    pw = secrets.token_urlsafe(12)
    ensure_user(db_session, email=email, password=pw, role=ORGANISER_ROLE)
    db_session.commit()

    with pytest.raises(HTTPException) as wrong_password:
        signin(SignInRequest(email=email, password=secrets.token_urlsafe(12)), db_session)
    with pytest.raises(HTTPException) as unknown_email:
        signin(SignInRequest(email=_email(), password=pw), db_session)

    assert wrong_password.value.status_code == SIGNIN_INVALID_CREDENTIALS[0]
    assert unknown_email.value.status_code == SIGNIN_INVALID_CREDENTIALS[0]
    assert wrong_password.value.detail == unknown_email.value.detail
    assert find_valid_session(db_session, "whatever") is None


def test_ac005_signin_names_the_password_field_when_it_is_missing(db_session: Session) -> None:
    email = _email()
    ensure_user(db_session, email=email, password=secrets.token_urlsafe(12), role=ORGANISER_ROLE)
    db_session.commit()

    with pytest.raises(HTTPException) as excinfo:
        signin(SignInRequest(email=email, password=""), db_session)

    assert excinfo.value.status_code == SIGNIN_PASSWORD_REQUIRED[0]


def test_ac006_signout_revokes_the_session_so_it_is_no_longer_valid(db_session: Session) -> None:
    email = _email()
    pw = secrets.token_urlsafe(12)
    ensure_user(db_session, email=email, password=pw, role=ORGANISER_ROLE)
    db_session.commit()
    token = signin(SignInRequest(email=email, password=pw), db_session).token
    user = find_user(db_session, email)
    assert user is not None

    result = signout(user, token, db_session)

    assert result.revoked is True
    assert find_valid_session(db_session, token) is None


def test_ac006_revoking_an_unknown_token_reports_nothing_revoked(db_session: Session) -> None:
    assert revoke_session(db_session, "not-a-real-token") is False
