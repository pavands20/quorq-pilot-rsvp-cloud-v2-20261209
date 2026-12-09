<!-- sdlc:auto:start adr -->
# ADR-0003: Use PostgreSQL 16 for Database

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Database technology does the project use? Decided in architecture v1.

## Considered Options

- PostgreSQL 16
- MySQL
- SQLite

## Decision Outcome

Chosen option: PostgreSQL 16, because Approved stack. Unique indexes enforce one organiser per email and one RSVP per email per event, ON DELETE CASCADE removes RSVPs with their event, and a transaction gives a race-free capacity check. Keeping guest emails in one trusted store makes the privacy rule simpler.

## Consequences

Timezone-correct future and auto-close checks rely on storing timestamptz plus the per-event IANA timezone and computing in that zone.
<!-- sdlc:auto:end adr -->