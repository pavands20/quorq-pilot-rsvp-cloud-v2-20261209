# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Organisers create and access their own accounts with email and password, with session security expressed as checkable outcomes (hashed passwords, sessions ending on sign-out/expiry, organiser pages unreachable when signed out). First phase of the delivery order and the foundation for all organiser features.

Goal: establish organiser account creation, sign-in/sign-out, and session-based protection of organiser pages as the foundational epic. Stories: US-001, US-002, US-003. Noted assumptions tied to this epic: delivered as a responsive web app (React/TypeScript frontend, FastAPI/Python backend, PostgreSQL), usable down to 360px wide; product is free with no billing; password reset by email is out of scope in this version because sending any email is out of scope.

**Related:** US-001, US-002, US-003

### EPIC-002 · approved · source: planning:EPIC-002

Organisers create events with title, optional description, future date/time, location and optional capacity, each getting a unique hard-to-guess public link; organisers can edit or delete only their own events and view a 'my events' list. Part of the first delivery phase.

Goal: deliver full event lifecycle management for organisers (create, edit, delete, list) scoped strictly to events they own. Stories: US-004, US-005, US-006, US-007. Noted assumptions: event date/time and the 'in the future' check are interpreted in the organiser's local timezone, captured per event and displayed consistently to guests; expected scale is small (tens to low hundreds of organisers, a handful of events each) with no high-concurrency load.

**Related:** US-004, US-005, US-006, US-007

### EPIC-003 · approved · source: planning:EPIC-003

Guests open a shared link and RSVP without creating an account; the public page shows only event details and the RSVP form, with no attendee counts, names or emails. Re-submitting with the same email updates the earlier answer rather than creating a duplicate. Second delivery phase.

Goal: enable account-free guest RSVP via a public event page, including update-by-resubmission behavior. Stories: US-008, US-009, US-010. Noted assumptions: a guest's RSVP is matched for updates solely by the email they type, with no verification, relying on the hard-to-guess link and private emails to keep exposure low; guest name and email are retained for the life of the event and removed when the event is deleted, with no self-service guest data deletion or formal GDPR tooling in this version.

**Related:** US-008, US-009, US-010

### EPIC-004 · approved · source: planning:EPIC-004

Capacity limits new Yes answers once reached, organisers can manually close and reopen RSVPs, and RSVPs auto-close once the event start time passes. Completes the second delivery phase.

Goal: enforce capacity constraints on Yes responses and give organisers (plus the system) control over when RSVPs are open. Stories: US-011, US-012, US-013. Noted assumption: the auto-close check uses the event's per-event timezone (the organiser's local time).

**Related:** US-011, US-012, US-013

### EPIC-005 · approved · source: planning:EPIC-005

Organisers view and filter the guest list for their own events, see a total headcount, and export one event's list as CSV; guest emails remain visible only to the owning organiser and never appear publicly. Third delivery phase.

Goal: give organisers visibility into and portability of their guest responses while keeping guest data private to the owning organiser. Stories: US-014, US-015.

**Related:** US-014, US-015

### SPRINT-1 · approved · source: planning:Sprint 1

First sprint of the approved plan (version 1), capacity 20 points. Goal: deliver organiser sign-up/sign-in/session protection and event creation with a public link.

Planned items: EPIC-001 (Organiser Accounts and Access, unassigned at epic level), US-001 Organiser sign-up with email and password (5 pts, backend-agent), US-002 Organiser sign-in and sign-out (3 pts, backend-agent), US-003 Protect organiser pages behind a valid session (3 pts, security-agent), EPIC-002 (Event Creation and Management, unassigned at epic level), US-004 Create an event with a unique public link (8 pts, backend-agent) with subtasks US-004-T1 Add events table migration (backend-agent), US-004-T2 Implement POST /events endpoint (backend-agent), US-004-T3 Build event creation form (frontend-agent), US-004-T4 Add validation test suite for event creation (qa-agent).

**Related:** EPIC-001, US-001, US-002, US-003, EPIC-002, US-004

### SPRINT-2 · approved · source: planning:Sprint 2

Second sprint of the approved plan (version 1), capacity 20 points. Goal: edit/delete own events, my-events list, public event page, and manual close/reopen of RSVPs.

Planned items: US-005 Edit own event (3 pts, backend-agent), US-006 Delete own event with confirmation (3 pts, backend-agent), US-007 My events list with response counts (5 pts, frontend-agent), US-008 View public event page via link (5 pts, frontend-agent), US-012 Close and reopen RSVPs manually (3 pts, backend-agent).

**Related:** US-005, US-006, US-007, US-008, US-012

### SPRINT-3 · approved · source: planning:Sprint 3

Third sprint of the approved plan (version 1), capacity 20 points. Goal: guest RSVP submission and updates, capacity enforcement, auto-close, and the organiser guest list view.

Planned items: US-009 Submit an RSVP (5 pts, backend-agent), US-010 Update my RSVP by re-entering the same email (3 pts, backend-agent), US-011 Enforce capacity on Yes answers (5 pts, backend-agent), US-013 Auto-close RSVPs after start time (2 pts, backend-agent), US-014 View and filter the guest list (5 pts, frontend-agent).

**Related:** US-009, US-010, US-011, US-013, US-014

### SPRINT-4 · approved · source: planning:Sprint 4

Fourth and final sprint of the approved plan (version 1), capacity 20 points. Goal: CSV export of the guest list.

Planned items: US-015 Export guest list as CSV (3 pts, backend-agent).

**Related:** US-015
<!-- sdlc:auto:end narrative -->
