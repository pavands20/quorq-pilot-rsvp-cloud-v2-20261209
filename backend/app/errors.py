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

# POST /events (AC-011): the title is present but longer than 120 characters.
EVENT_TITLE_TOO_LONG = (
    status.HTTP_400_BAD_REQUEST,
    "The title field is invalid: it must be at most 120 characters.",
)

# POST /events (AC-011): the description is present but longer than 2000 characters.
EVENT_DESCRIPTION_TOO_LONG = (
    status.HTTP_400_BAD_REQUEST,
    "The description field is invalid: it must be at most 2000 characters.",
)

# POST /events (AC-011): the location is present but longer than 200 characters.
EVENT_LOCATION_TOO_LONG = (
    status.HTTP_400_BAD_REQUEST,
    "The location field is invalid: it must be at most 200 characters.",
)

# POST /events (AC-010): the capacity is present but not a whole number between 1 and 1000.
EVENT_CAPACITY_INVALID = (
    status.HTTP_400_BAD_REQUEST,
    "The capacity field is invalid: it must be a whole number between 1 and 1000.",
)

# POST /events (AC-011): the date/time, read in the event's timezone, is not in the future.
EVENT_START_IN_PAST = (
    status.HTTP_400_BAD_REQUEST,
    "The date/time field is invalid: it must be in the future.",
)

# GET/PATCH/DELETE /events/{id} (AC-013, NFR-009): the event does not exist, or it
# belongs to another organiser. Both cases share this message and status, so an
# organiser can never tell another organiser's event apart from a missing one.
EVENT_NOT_FOUND = (
    status.HTTP_404_NOT_FOUND,
    "Event not found.",
)

# PATCH /events/{id}/rsvp-status (AC-032): reopening is refused once the event's
# start time, read in its own timezone, has already passed.
EVENT_RSVP_REOPEN_AFTER_START = (
    status.HTTP_400_BAD_REQUEST,
    "RSVPs cannot be reopened: this event's start time has already passed.",
)

# GET /public/events/{token} (AC-021): no event has this public token.
PUBLIC_EVENT_NOT_FOUND = (
    status.HTTP_404_NOT_FOUND,
    "This event could not be found.",
)
