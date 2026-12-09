# Traceability Matrix

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start legend -->
Built from recorded links, not written by a model: requirement key → plan item (`source_stable_key`) → development ticket (`stable_key`) → the ticket's test steps → the last live deployment that started after the work finished. **AC tests** counts the story's acceptance criteria that have a test case, and those whose test cases all passed in the latest finished E2E run. **Tests** counts the tests written for the story, and **Result** how many last passed, how many failed and when, as of this page's generation; the Documentation tab shows them live.
<!-- sdlc:auto:end legend -->

<!-- sdlc:auto:start matrix -->
| Requirement | Epic | Title | Plan items | Sprint | Design | Code | Commits | Ticket | Test step | Tests | Result | AC tests | Deployed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US-001 | EPIC-001 | Organiser sign-up with email and password | US-001 | 1 | POST /auth/signup, api, db, organisers, web_spa | backend/alembic/versions/0002_unique_user_email.py, backend/app/auth.py, backend/app/errors.py, backend/app/main.py, backend/app/models.py +30 more | f32b9c3 | delivered | succeeded | 0 | No tests | 0/3 tested · 0/3 passing | 645ea749177d |
| US-002 | EPIC-001 | Organiser sign-in and sign-out | US-002 | 1 | POST /auth/signin, POST /auth/signout, api, db, organisers, sessions, web_spa | .env.example, backend/alembic/versions/0003_sessions.py, backend/app/auth.py, backend/app/errors.py, backend/app/models.py +10 more | 37d091e | delivered | succeeded | 0 | No tests | 0/3 tested · 0/3 passing | 645ea749177d |
| US-003 | EPIC-001 | Protect organiser pages behind a valid session | US-003 | 1 | api, sessions, web_spa | backend/tests/integration/test_us003_protected_pages.py, frontend/src/App.tsx, frontend/src/lib/session-guard.test.tsx, frontend/src/lib/session-guard.tsx, frontend/src/screens/SignIn.test.tsx | fe3ec24 | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 645ea749177d |
| US-004 | EPIC-002 | Create an event with a unique public link | US-004, US-004-T1, US-004-T2, US-004-T3, US-004-T4 | 1 | POST /events, api, db, events, web_spa | backend/alembic/versions/0004_events.py, backend/app/errors.py, backend/app/main.py, backend/app/models.py, backend/app/routers/events.py +7 more | 31ae13a | delivered | succeeded | 0 | No tests | 0/3 tested · 0/3 passing | 645ea749177d |
| US-005 | EPIC-002 | Edit own event | US-005 | 2 | PATCH /events/{id}, api, db, events, web_spa | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-006 | EPIC-002 | Delete own event with confirmation | US-006 | 2 | DELETE /events/{id}, api, db, events, rsvps, web_spa | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-007 | EPIC-002 | My events list with response counts | US-007 | 2 | GET /events, api, db, events, rsvps, web_spa | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-008 | EPIC-003 | View public event page via link | US-008 | 2 | GET /public/events/{token}, api, events, web_spa | — | — | not started | not run | 0 | No tests | 0/4 tested · 0/4 passing | — |
| US-009 | EPIC-003 | Submit an RSVP | US-009 | 3 | POST /public/events/{token}/rsvp, api, db, events, rsvps, web_spa | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-010 | EPIC-003 | Update my RSVP by re-entering the same email | US-010 | 3 | POST /public/events/{token}/rsvp, api, db, rsvps | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-011 | EPIC-004 | Enforce capacity on Yes answers | US-011 | 3 | POST /public/events/{token}/rsvp, api, db, events, rsvps | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-012 | EPIC-004 | Close and reopen RSVPs manually | US-012 | 2 | PATCH /events/{id}/rsvp-status, api, db, events, web_spa | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-013 | EPIC-004 | Auto-close RSVPs after start time | US-013 | 3 | GET /public/events/{token}, api, events | — | — | not started | not run | 0 | No tests | 0/1 tested · 0/1 passing | — |
| US-014 | EPIC-005 | View and filter the guest list | US-014 | 3 | GET /events/{id}/rsvps, api, db, events, rsvps, web_spa | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-015 | EPIC-005 | Export guest list as CSV | US-015 | 4 | GET /events/{id}/rsvps.csv, api, db, events, rsvps | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
<!-- sdlc:auto:end matrix -->
