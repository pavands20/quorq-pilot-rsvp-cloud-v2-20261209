"""Organiser sign-up (US-001) and sign-in/sign-out (US-002).

POST /auth/signup validates the email and password, hashes the password (NFR-004),
creates the organiser and signs them in with the same session token /auth/login issues.

POST /auth/signin checks the email and password against `users` and, on a match,
starts a session in `sessions` (AC-004); any mismatch is refused with the same
generic error either way (AC-005, NFR-006). POST /auth/signout revokes the caller's
session (AC-006); app.auth.current_user refuses a revoked or expired one on every
other organiser route.
"""

import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import (
    ORGANISER_ROLE,
    create_session,
    current_token,
    current_user,
    ensure_user,
    find_user,
    revoke_session,
    user_id,
    verify_password,
)
from app.database import get_db
from app.errors import (
    SIGNIN_INVALID_CREDENTIALS,
    SIGNIN_PASSWORD_REQUIRED,
    SIGNUP_EMAIL_ALREADY_REGISTERED,
    SIGNUP_INVALID_EMAIL,
    SIGNUP_PASSWORD_TOO_SHORT,
)
from app.models import User
from app.schemas import (
    SignInRequest,
    SignInResponse,
    SignOutResponse,
    SignupRequest,
    SignupResponse,
)

router = APIRouter(prefix="/auth", tags=["Auth"])

MIN_PASSWORD_LENGTH = 8
# Simple, deliberately permissive shape check (AC-002): something@something.something,
# no whitespace. Rejecting a real address nobody uses beats accepting "not-an-email".
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_signup(email: str, password: str) -> None:
    """Raises the field-specific error (AC-002) the fields fail, if any."""
    if not _EMAIL_RE.match(email):
        raise HTTPException(*SIGNUP_INVALID_EMAIL)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(*SIGNUP_PASSWORD_TOO_SHORT)


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    responses={
        SIGNUP_INVALID_EMAIL[0]: {"description": SIGNUP_INVALID_EMAIL[1]},
        SIGNUP_PASSWORD_TOO_SHORT[0]: {"description": SIGNUP_PASSWORD_TOO_SHORT[1]},
        SIGNUP_EMAIL_ALREADY_REGISTERED[0]: {"description": SIGNUP_EMAIL_ALREADY_REGISTERED[1]},
    },
)
def signup(body: SignupRequest, session: Annotated[Session, Depends(get_db)]) -> SignupResponse:
    email = body.email.strip()
    validate_signup(email, body.password)
    if find_user(session, email) is not None:
        raise HTTPException(*SIGNUP_EMAIL_ALREADY_REGISTERED)
    ensure_user(session, email=email, password=body.password, role=ORGANISER_ROLE)
    session.commit()
    user = find_user(session, email)
    assert user is not None  # just created, in the same session
    # The same opaque, revocable, TTL-respecting session /auth/signin starts (AC-001
    # "signed in to my organiser area"), not a long-lived JWT: so a signed-up session
    # expires and is revoked exactly like a signed-in one (AC-008).
    token = create_session(session, user)
    session.commit()
    return SignupResponse(id=user_id(user), token=token)


@router.post(
    "/signin",
    responses={
        SIGNIN_PASSWORD_REQUIRED[0]: {"description": SIGNIN_PASSWORD_REQUIRED[1]},
        SIGNIN_INVALID_CREDENTIALS[0]: {"description": SIGNIN_INVALID_CREDENTIALS[1]},
    },
)
def signin(body: SignInRequest, session: Annotated[Session, Depends(get_db)]) -> SignInResponse:
    if not body.password:
        raise HTTPException(*SIGNIN_PASSWORD_REQUIRED)
    user = find_user(session, body.email.strip())
    if user is None or not verify_password(body.password, user.password_hash or ""):
        # Same error, same status, whether the email is unknown or the password is
        # wrong (AC-005, NFR-006): neither is revealed.
        raise HTTPException(*SIGNIN_INVALID_CREDENTIALS)
    token = create_session(session, user)
    session.commit()
    return SignInResponse(token=token)


@router.post("/signout")
def signout(
    user: Annotated[User, Depends(current_user)],
    token: Annotated[str, Depends(current_token)],
    session: Annotated[Session, Depends(get_db)],
) -> SignOutResponse:
    revoked = revoke_session(session, token)
    session.commit()
    return SignOutResponse(revoked=revoked)
