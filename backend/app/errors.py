"""Error codes routes declare in their OpenAPI responses.

One constant per error an endpoint can return: its HTTP status and a short, fixed
message. A handler raises `HTTPException(*ERROR_CONSTANT)` verbatim once it has logic;
a route stub only lists the constant's status in `responses={...}` so the OpenAPI
document (and the generated client) already describe the failure shapes.
"""

from fastapi import status

# POST /auth/signup (AC-002): the password is present but shorter than 8 characters.
SIGNUP_PASSWORD_TOO_SHORT = (
    status.HTTP_400_BAD_REQUEST,
    "The password field is invalid: it must be at least 8 characters.",
)

# POST /auth/signup (AC-002): the email is not a valid email address.
SIGNUP_INVALID_EMAIL = (
    status.HTTP_400_BAD_REQUEST,
    "The email field is invalid: it is not a valid email address.",
)

# POST /auth/signup (AC-003): an account already exists for this email.
SIGNUP_EMAIL_ALREADY_REGISTERED = (
    status.HTTP_409_CONFLICT,
    "This email is already registered.",
)

# POST /auth/signin (AC-005, NFR-006): the email is unknown or the password does not
# match it. The same message and status for both, so neither is revealed.
SIGNIN_INVALID_CREDENTIALS = (
    status.HTTP_401_UNAUTHORIZED,
    "Incorrect email or password.",
)

# POST /auth/signin (AC-005, NFR-003): the password field is empty.
SIGNIN_PASSWORD_REQUIRED = (
    status.HTTP_400_BAD_REQUEST,
    "The password field is invalid: it is required.",
)
