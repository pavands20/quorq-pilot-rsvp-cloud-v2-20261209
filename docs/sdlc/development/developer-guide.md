# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `3e9966b` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
This repository is a generated demo for an event RSVP product and is split into two independently runnable apps that are not yet wired together: a Vite + React 19 single-page frontend whose approved screens currently render from seeded sample data, and a FastAPI 0.115 backend that only implements health, login and 'who am I' endpoints while every other route from the approved API spec is a typed stub returned until a handler is written. The backend uses SQLAlchemy 2.0 models, Pydantic 2.9 schemas (camelCased via a shared ApiModel base), and Alembic migrations that run automatically on startup against either a local SQLite file (default) or PostgreSQL 16 (the approved production database, also used for the backend's own test suite).
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Python 3.12
- Node.js with npm
- Docker and Docker Compose (to run the PostgreSQL 16 service in docker-compose.yml)
- PostgreSQL 16 (via docker-compose, required for the backend's pytest suite)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy .env.example to .env and fill in any values it defines (used by the backend/frontend configuration).
3. Start the database: docker compose up -d db (brings up PostgreSQL 16 on port 5432).
4. Backend: cd backend && pip install -r requirements.txt
5. Backend: optionally set DATABASE_URL to point at PostgreSQL (e.g. the docker-compose db); otherwise it defaults to a local sqlite:///./app.db file.
6. Backend: uvicorn app.main:app --reload (applies Alembic migrations and seeds initial users on startup, then serves on port 8000).
7. Frontend: cd frontend && npm install
8. Frontend: optionally set VITE_API_BASE_URL (defaults to http://localhost:8000) and VITE_API_PROJECT_ID if the backend expects a shared bearer.
9. Frontend: npm run dev (serves the SPA, by default against http://localhost:5173).
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev | `uvicorn app.main:app --reload` | Runs the FastAPI app from backend/, applying pending Alembic migrations and seeding initial users on startup. |
| db | `docker compose up -d db` | Starts the PostgreSQL 16 service defined in docker-compose.yml. |
| frontend dev | `npm run dev` | Starts the Vite dev server for the React SPA. |
| frontend build | `npm run build` | Bundles the frontend app with Vite; does not typecheck. |
| frontend preview | `npm run preview` | Serves the production build locally. |
| gen:api | `npm run gen:api` | Exports the backend's OpenAPI spec and regenerates frontend/src/api/schema.ts from it. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `.devcontainer` | VS Code devcontainer configuration for a consistent development environment. |
| `.quorq` | Quorq platform metadata (handoff.json) used by the generating platform, not application code. |
| `backend` | FastAPI service: app code, Alembic migrations, scripts and tests. |
| `backend/app` | Application package: main.py entrypoint, database.py session setup, models.py, schemas.py, auth.py, api_model.py, seed.py, and routers/. |
| `backend/alembic` | Alembic migration environment and versioned migration scripts that define the database schema. |
| `backend/scripts` | Utility scripts: export_openapi.py (generates the OpenAPI JSON) and smoke.py. |
| `backend/tests` | Pytest suite split into unit/ and integration/ tests, with shared fixtures in conftest.py. |
| `frontend` | Vite + React 19 single-page application (the approved, reviewed UI). |
| `frontend/src` | App source: blocks/ (UI building blocks), api/ (generated OpenAPI client and schema), lib/ (api/session helpers, navigation, icons, ui), main.tsx entrypoint. |
| `frontend/e2e` | Playwright end-to-end acceptance specs and support helpers, run against a locally built app or a deployed URL. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend API models all extend ApiModel (app/api_model.py) so JSON payloads use camelCase field names.
- One router per architecture component that owns endpoints (backend/app/routers/), included into the FastAPI app in main.py.
- Unimplemented endpoints return a typed StubResponse rather than erroring, keeping the service startable and its OpenAPI document complete before handlers are written.
- Schemas are paired per entity (e.g. UserCreate / UserRead) rather than shared request/response models.
- Database schema changes go through Alembic migrations only; the app never uses create_all, and runs 'alembic upgrade head' automatically at startup.
- Frontend calls the backend only through the generated client in src/api/client.ts (produced by npm run gen:api), not via ad hoc fetch calls.
- Frontend session token is stored in localStorage and attached as a bearer header ahead of any shared project bearer.
- Code style is enforced by ESLint + Prettier on the frontend and Ruff on the backend.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| frontend unit tests | `npm test` | Runs Vitest component tests located beside the components they cover (jsdom environment). |
| frontend e2e tests | `npm run test:e2e:install && npm run test:e2e` | Installs the Chromium browser then runs Playwright acceptance specs from frontend/e2e; boots the backend and a production frontend build automatically unless E2E_BASE_URL is set. |
| frontend lint | `npm run lint` | Runs ESLint over the frontend app; this is the gate the platform runs during development. |
| backend tests | `pytest` | Runs the backend's unit and integration tests from backend/; requires a PostgreSQL database (see TESTING.md) and writes a JUnit report to reports/junit/pytest.xml. |
| backend lint | `ruff check .` | Lints the backend Python code with Ruff. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails to start with an error about alembic.ini being missing. | Ensure alembic.ini and the alembic/ directory sit beside backend/app/ (they are copied explicitly in the Dockerfile); restore them if removed. |
| Backend pytest run fails or behaves unexpectedly against the default database. | The backend defaults to a local SQLite file, but the test suite expects PostgreSQL. Start it with docker compose up -d db and point DATABASE_URL at that instance before running pytest (see TESTING.md). |
| Frontend SPA calls to the backend are blocked by the browser (CORS). | Set ALLOWED_ORIGINS on the backend (comma-separated origins) to include the frontend's origin; in development the backend already allows http://localhost:5173 and http://127.0.0.1:5173 by default. |
| npm run build succeeds but the app doesn't actually typecheck cleanly. | npm run build does not run tsc; run npm run typecheck (tsc --noEmit) separately to catch type errors before they surface elsewhere. |
| Playwright e2e tests fail to launch Chromium. | Run npm run test:e2e:install first to fetch the Chromium browser binary. |
<!-- sdlc:auto:end troubleshooting -->
