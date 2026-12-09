# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Organisers create and access their own accounts with email and password; sign-in and session security are checkable outcomes (hashed passwords, sessions end on sign-out/expiry, signed-out users blocked from organiser pages). First phase of the delivery order.

Assumptions: delivered as a responsive web app (React/TypeScript frontend, FastAPI/Python backend, PostgreSQL), usable down to 360px wide; product is free with no billing; password reset by email is out of scope since sending any email is out of scope.

**Related:** US-001, US-002, US-003

### EPIC-002 · approved · source: planning:EPIC-002

Organisers create events and manage only their own: title, optional description, future date/start time, location, optional capacity, each with a unique hard-to-guess public link. Organisers edit/delete their own events and view a 'my events' list. Part of the first delivery phase.

Assumptions: event date/time and the 'in the future' check are interpreted in the organiser's local timezone, captured per event and displayed consistently to guests; expected scale is small (tens to low hundreds of organisers, a handful of events each) with no high-concurrency load.

**Related:** US-004, US-005, US-006, US-007

### EPIC-003 · approved · source: planning:EPIC-003

Guests open a shared link and RSVP without an account. The public page shows only event details and the RSVP form -- no attendee counts, names or emails. Re-submitting with the same email updates the earlier answer. Second delivery phase.

Assumptions: a guest's RSVP is matched for updates solely by the typed email, with no verification, since no emails are sent (hard-to-guess link and private emails keep exposure low); guest name and email are retained for the life of the event and removed when the event is deleted, with no self-service guest data deletion or formal GDPR tooling in this version.

**Related:** US-008, US-009, US-010

### EPIC-004 · approved · source: planning:EPIC-004

Capacity limits new Yes answers, and organisers can close and reopen RSVPs; RSVPs also auto-close once the start time passes. Completes the second delivery phase.

Assumption: the auto-close check uses the event's per-event timezone (the organiser's local time).

**Related:** US-011, US-012, US-013

### EPIC-005 · approved · source: planning:EPIC-005

Organisers view and filter the guest list for their own events, see a total headcount, and export one event's list as CSV. Guest emails remain visible only to the owning organiser and never appear publicly. Third delivery phase.

**Related:** US-014, US-015
<!-- sdlc:auto:end narrative -->
