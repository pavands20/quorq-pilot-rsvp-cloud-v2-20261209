# Architecture

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Overview

### ARCH-OVERVIEW · approved · source: architecture:summary

Lightweight responsive web app for small organisers to publish events and collect account-free guest RSVPs. A React SPA serves both organiser and public/guest views, calling a FastAPI backend that enforces all business rules against PostgreSQL, running on AWS.

Architecture v1, status approved. Single React 19 TypeScript SPA serves the organiser area (sign-up/in, create/edit/delete events, my-events list, guest list, CSV export) and public event/RSVP pages. FastAPI 0.115 backend enforces: future event date/time validated in a per-event timezone, capacity blocking of new Yes RSVPs once Yes+extras reach the cap, one RSVP per email per event (upsert), and manual plus automatic RSVP closing. Data is stored in PostgreSQL 16. Organiser auth uses server-side sessions with an opaque bearer token because the SPA and API are served from separate origins. Deployment: static hosting for the React build, a single container for FastAPI, managed PostgreSQL with automated backups, all on AWS.

### ARCH-COMP-WEB-SPA · approved · source: architecture:components:web_spa

Organiser & Guest Web App: a React 19 SPA covering both the session-protected organiser pages and the public event/RSVP pages.

Component: Organiser & Guest Web App (React 19). Serves organiser pages gated behind a session token and public event/RSVP pages with no login. Responsive down to 360px width. Formats event date/time in the event's own timezone. Reads the API base URL from the VITE_API_BASE_URL environment variable.

### ARCH-COMP-API · approved · source: architecture:components:api

RSVP API: FastAPI backend that owns all validation and business logic -- auth, event CRUD, public event retrieval, RSVP submit/update, close/auto-close, guest list and CSV export.

Component: RSVP API (FastAPI 0.115). Responsibilities: request validation, organiser sessions, event CRUD, public event retrieval, RSVP submit/update with a transactional capacity check, RSVP close/auto-close, guest list retrieval and CSV export.

### ARCH-COMP-DB · approved · source: architecture:components:db

Relational Store: PostgreSQL 16 database holding organisers, sessions, events and RSVPs with uniqueness and cascade-delete constraints.

Component: Relational Store (PostgreSQL 16). Stores organisers (with hashed passwords), sessions, events and RSVPs. Enforces unique organiser email, unique RSVP per email per event, and cascading delete of RSVPs when their parent event is deleted.

### ARCH-CP-SIGNIN · approved · source: architecture:critical_paths:signin

Organiser sign-in and session protection critical path: password-hash verification, opaque session token issuance and validation, sign-out revocation.

Organiser signs in with email and password; backend verifies the password hash and issues an opaque session token with an expiry. Subsequent organiser requests present the token, which is validated and must be unexpired and not revoked. Sign-out revokes the token. Failed sign-in returns a single generic error message (no detail on whether email or password was wrong).

### ARCH-CP-RSVP · approved · source: architecture:critical_paths:rsvp_submit

Guest RSVP submit/update critical path: transactional check of open status, upsert by email, and capacity enforcement for Yes responses.

Guest submits name, email, response and extra guests on a public event page. In one transaction the backend: (1) checks RSVPs are open (not manually closed and the event start time has not passed), (2) upserts the RSVP by (event_id, email) so a repeat submission updates the prior answer, and (3) for a Yes response, verifies remaining capacity against the summed Yes responses plus their extras, refusing with the message 'This event is full' when capacity is reached.

### ARCH-CP-CREATE-EVENT · approved · source: architecture:critical_paths:create_event

Create-event critical path: field validation, future-start-time check in the event's timezone, and generation of a unique public link.

A signed-in organiser creates an event. The backend validates field lengths, capacity range, and that the start time is in the future in the chosen per-event timezone, then generates a cryptographically random public token and persists the event as owned by that organiser.

### ARCH-DATA-MODEL · approved · source: architecture:entities

Four core tables: organisers, sessions, events and rsvps, with ownership and cascade relationships.

Entities: organisers(id, email, password_hash, created_at); sessions(token, organiser_id, created_at, expires_at, revoked_at); events(id, organiser_id, public_token, title, description, location, start_at, timezone, capacity, rsvps_closed, created_at, updated_at); rsvps(id, event_id, name, email, response, extra_guests, answered_at). Sessions reference their organiser; events reference their owning organiser and carry a unique public_token; rsvps reference their event and are deleted via cascade when the event is deleted.

### ARCH-API-SURFACE · approved · source: architecture:endpoints

Full REST surface for auth, organiser event management, guest-list/CSV export, and public event/RSVP access.

Auth: POST /auth/signup (create organiser, refuse invalid email/short password/duplicate email), POST /auth/signin (returns opaque session token, generic error on mismatch), POST /auth/signout (revokes current token). Organiser event management: GET /events (list own events, upcoming then past, with Yes/No/Maybe counts), POST /events (create, validates lengths/capacity 1-1000/future start in timezone, returns public link), GET /events/{id} (fetch own event for editing, refused if not owner), PATCH /events/{id} (edit own event with creation validation rules), DELETE /events/{id} (delete own event, client confirms first, cascades to RSVPs and invalidates public link), PATCH /events/{id}/rsvp-status (close or reopen RSVPs; reopen refused if start time has passed). Guest data for owner: GET /events/{id}/rsvps (guest list with name, email, response, extras, answered_at, Yes-plus-extras headcount, optional response filter), GET /events/{id}/rsvps.csv (CSV export, owner only). Public: GET /public/events/{token} (event page data in event timezone plus open/closed state, no attendee data, 404 message if link unknown), POST /public/events/{token}/rsvp (submit or update RSVP, upsert by email, enforces capacity on Yes and closed/auto-closed state).

### ARCH-DEPLOYMENT · approved · source: architecture:deployment_nodes

AWS deployment topology: static SPA hosting, a single Fargate API container, and managed PostgreSQL.

Deployment nodes: Web SPA Hosting -- React build served as static assets via S3 + CloudFront. API Container -- FastAPI run on ECS Fargate as a single task, Python 3.12 with Uvicorn. Database -- Amazon RDS for PostgreSQL 16.

### ARCH-TECH-FRONTEND · approved · source: architecture:technology_decisions:frontend

Frontend stack decision: React 19 TypeScript SPA (Vite), chosen over Vue and Svelte.

Approved stack: React 19, built as a TypeScript SPA with Vite. Rationale: the component model adapts the public event page and RSVP form cleanly from a 360px phone to desktop, and TypeScript catches email-format, 0-5 extras, and length-limit validation issues before they reach a guest. Alternatives considered: Vue, Svelte.

### ARCH-TECH-BACKEND · approved · source: architecture:technology_decisions:backend

Backend stack decision: FastAPI 0.115, chosen over Flask and Django REST Framework.

Approved stack: FastAPI 0.115. Rationale: its request validation expresses the product's rules directly (future date/time, capacity blocking, same-email-updates-prior-answer, close/reopen), and a single CSV endpoint covers the export at the expected tens-to-hundreds scale. Alternatives considered: Flask, Django REST Framework.

### ARCH-TECH-DATABASE · approved · source: architecture:technology_decisions:database

Database stack decision: PostgreSQL 16, chosen over MySQL and SQLite.

Approved stack: PostgreSQL 16. Rationale: unique indexes enforce one organiser per email and one RSVP per email per event, ON DELETE CASCADE removes RSVPs with their event, and a transaction gives a race-free capacity check. Keeping guest emails in one trusted store simplifies the privacy rule. Alternatives considered: MySQL, SQLite.

### ARCH-TECH-CLOUD · approved · source: architecture:technology_decisions:cloud

Cloud platform decision: AWS, chosen over GCP and Azure.

Approved stack: AWS. Rationale: static hosting (S3/CloudFront) for the React build, one Fargate task for FastAPI, and managed RDS PostgreSQL let the system start small for the demo and scale later without re-platforming, with automated backups protecting data from day one. Alternatives considered: GCP, Azure.
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start building-blocks -->
## Building Block View

| ID | Name | Technology | Responsibility | Depends on |
|---|---|---|---|---|
| web_spa | Organiser & Guest Web App | React 19 | React SPA serving organiser pages (behind a session token) and public event/RSVP pages; responsive down to 360px; formats event date/time in the event's timezone; reads API base URL from VITE_API_BASE_URL | api |
| api | RSVP API | FastAPI 0.115 | FastAPI backend handling validation, organiser sessions, event CRUD, public event retrieval, RSVP submit/update with transactional capacity check, RSVP close/auto-close, guest list and CSV export | db |
| db | Relational Store | PostgreSQL 16 | Stores organisers (hashed passwords), sessions, events and RSVPs; enforces unique organiser email, unique RSVP per email per event, and cascading delete of RSVPs with their event | — |

```mermaid
graph TD
  c_web_spa["Organiser & Guest Web App"]
  c_api["RSVP API"]
  c_db["Relational Store"]
  c_web_spa --> c_api
  c_api --> c_db
```
<!-- sdlc:auto:end building-blocks -->

<!-- sdlc:auto:start runtime -->
## Runtime View

### Organiser sign-in and session protection

Organiser signs in with email and password; backend verifies the hash and issues an opaque session token with an expiry. Subsequent organiser requests present the token, which is validated and must be unexpired and not revoked. Sign-out revokes it. Failed sign-in gives one generic message.

- **Components:** web_spa, api, db
- **Modules:** auth_router, session_service, password_hasher
- **Key functions:** sign_in(email, password), create_session(organiser_id), resolve_session(token), revoke_session(token)

```mermaid
sequenceDiagram
  participant U as Browser
  participant A as API
  participant D as DB
  U->>A: POST /auth/signin email, password
  A->>D: select organiser by email
  D-->>A: organiser row or none
  A->>A: verify password hash - generic error on mismatch
  A->>D: insert session token, expires_at
  A-->>U: 200 token in body
  U->>A: GET /events Authorization Bearer token
  A->>D: resolve session - check not expired or revoked
  D-->>A: organiser_id
  A-->>U: 200 my events
```

### Guest RSVP submit, update and capacity check

Guest submits name, email, response and extras on a public event. In one transaction the backend checks RSVPs are open (not closed and start time not passed), upserts by (event_id, email), and for a Yes verifies remaining capacity against the summed Yes+extras, refusing with 'This event is full' when full.

- **Components:** web_spa, api, db
- **Modules:** public_router, rsvp_service, capacity_service
- **Key functions:** submit_rsvp(token, payload), upsert_rsvp(event_id, email, data), remaining_capacity(event_id), is_open(event)

```mermaid
sequenceDiagram
  participant G as Guest
  participant A as API
  participant D as DB
  G->>A: POST /public/events/token/rsvp name, email, response, extras
  A->>D: begin transaction - load event by public_token
  A->>A: check open - not closed and start not passed
  A->>D: select existing rsvp by event_id and email
  A->>D: sum Yes plus extras for capacity
  A->>A: if Yes and over capacity refuse This event is full
  A->>D: insert or update rsvp, commit
  A-->>G: 200 saved or 409 full or 403 closed
```

### Create event with unique public link

Signed-in organiser creates an event. Backend validates lengths, capacity range and that start time is in the future in the chosen per-event timezone, then generates a cryptographically random public token and persists the event owned by the organiser.

- **Components:** web_spa, api, db
- **Modules:** events_router, event_service, token_generator, timezone_validator
- **Key functions:** create_event(organiser_id, payload), generate_public_token(), validate_future(start_at, timezone)

```mermaid
sequenceDiagram
  participant O as Organiser
  participant A as API
  participant D as DB
  O->>A: POST /events title, start, timezone, capacity Bearer token
  A->>A: validate lengths, capacity 1-1000, future in timezone
  A->>A: generate hard-to-guess public_token
  A->>D: insert event owned by organiser
  D-->>A: event row
  A-->>O: 201 event with public link
```
<!-- sdlc:auto:end runtime -->

<!-- sdlc:auto:start deployment-view -->
## Deployment View

| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| Web SPA Hosting | React build on S3 + CloudFront | Static assets | CDN edge cache | dev |
| API Container | FastAPI on ECS Fargate (single task) | Python 3.12 + Uvicorn | Single task for demo scale; scale task count later | dev |
| Database | Amazon RDS for PostgreSQL 16 | PostgreSQL 16 | Single instance with automated backups | dev |

| Source | Target | Protocol |
|---|---|---|
| Web SPA Hosting | API Container | HTTPS |
| API Container | Database | PostgreSQL/TLS |

```mermaid
graph LR
  n_Web_SPA_Hosting["Web SPA Hosting<br/>React build on S3 + CloudFront"]
  n_API_Container["API Container<br/>FastAPI on ECS Fargate (single task)"]
  n_Database["Database<br/>Amazon RDS for PostgreSQL 16"]
  n_Web_SPA_Hosting -->|"HTTPS"| n_API_Container
  n_API_Container -->|"PostgreSQL/TLS"| n_Database
```
<!-- sdlc:auto:end deployment-view -->

<!-- sdlc:auto:start decisions -->
## Architecture Decisions

| Layer | Choice | ADR |
|---|---|---|
| Frontend | React 19 | [ADR-0001](adr/frontend.md) |
| Backend | FastAPI 0.115 | [ADR-0002](adr/backend.md) |
| Database | PostgreSQL 16 | [ADR-0003](adr/database.md) |
| Cloud | AWS | [ADR-0004](adr/cloud.md) |
<!-- sdlc:auto:end decisions -->

<!-- sdlc:auto:start links -->
## Related Documents

- [Data Model](data-model.md)
- [API Specification](api/openapi.yaml)
- [Architecture Decision Records](adr/README.md)
<!-- sdlc:auto:end links -->
