<!-- sdlc:auto:start adr -->
# ADR-0002: Use FastAPI 0.115 for Backend

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Backend technology does the project use? Decided in architecture v1.

## Considered Options

- FastAPI 0.115
- Flask
- Django REST Framework

## Decision Outcome

Chosen option: FastAPI 0.115, because Approved stack. Its request validation expresses this product's rules directly (future date/time, capacity blocking, same-email-updates-prior-answer, close/reopen), and a single CSV endpoint covers the export at the expected tens-to-hundreds scale.

## Consequences

Capacity and upsert correctness depend on wrapping the RSVP check-and-write in one database transaction rather than relying on application-level ordering.
<!-- sdlc:auto:end adr -->