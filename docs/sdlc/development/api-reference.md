# API Reference

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start endpoints -->
| Method | Path | Handler | Source | Summary |
|---|---|---|---|---|
| POST | /auth/login | login | `backend/app/auth.py:130` | — |
| GET | /auth/me | me | `backend/app/auth.py:138` | — |
| GET | /health | health | `backend/app/main.py:87` | Liveness probe, and the only route here that is not a stub. |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- DELETE /events/{id}
- GET /events
- GET /events/{id}
- GET /events/{id}/rsvps
- GET /events/{id}/rsvps.csv
- GET /public/events/{token}
- PATCH /events/{id}
- PATCH /events/{id}/rsvp-status
- POST /auth/signin
- POST /auth/signout
- POST /auth/signup
- POST /events
- POST /public/events/{token}/rsvp

**Code only:**

- GET /auth/me
- POST /auth/login
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `3e9966b`
<!-- sdlc:auto:end source -->
