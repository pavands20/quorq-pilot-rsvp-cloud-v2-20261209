"""Organiser sign-up (US-001): POST /auth/signup.

Validates the email and password, hashes the password (NFR-004), creates the
organiser and signs them in with the same session token /auth/login issues.
"""

import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import ORGANISER_ROLE, ensure_user, find_user, issue_token, user_id
from app.database import get_db
from app.errors import (
    SIGNUP_EMAIL_ALREADY_REGISTERED,
    SIGNUP_INVALID_EMAIL,
    SIGNUP_PASSWORD_TOO_SHORT,
)
from app.schemas import SignupRequest, SignupResponse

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
    return SignupResponse(id=user_id(user), token=issue_token(user))
