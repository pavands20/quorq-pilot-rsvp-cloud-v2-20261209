# Product Requirements

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Summary

### REQ-TECHSTACK · approved · source: requirements:technology-stack

Technology stack approved by the product owner for the demo build: FastAPI backend, AWS cloud, PostgreSQL database, React (TypeScript) frontend. Design must use exactly these, no substitutions.

- Backend: FastAPI 0.115 -- chosen because the rules are mostly validation (future date/time, capacity blocking, same-email-updates-prior-answer, close/reopen); FastAPI's built-in request validation expresses these directly and comfortably handles tens to low hundreds of organisers with no high-concurrency load; CSV export of one event's guest list is a straightforward endpoint.
- Cloud: AWS -- fits a product meant to grow from a demo: start small (single container for FastAPI, static hosting for the React build, managed PostgreSQL) and scale later without re-platforming; managed Postgres gives automated backups from day one, important since deleting an event is the only way guest data is removed.
- Database: PostgreSQL 16 -- events, organisers and RSVPs are clearly related records; needs reliable constraints (one RSVP per email per event, delete cascading from event to RSVPs, refusing duplicate organiser emails); a unique index plus a transaction gives the capacity check without race conditions; keeping guest emails private is simpler in one trusted store.
- Frontend: React 19 (TypeScript) -- public event page must load in under 2 seconds and the RSVP form must stay usable on a 360px phone; React's component model adapts the interface from phone to desktop, and TypeScript catches form-validation mistakes (email format, 0-5 extras rule, 120/2000/200 length limits) before they reach a guest.

### REQ-SERVICES · approved · source: requirements:purpose-and-users

The app serves two kinds of users with distinct access: Organisers (account-holding event owners) and Guests (anonymous respondents).

- Organiser: signs up with email and password, creates and manages their own events, and sees the guest lists of their own events only.
- Guest: opens a shared event link and answers the RSVP; no account and no login is required.
- Purpose: small organisers (clubs, teams, friends) need a simple way to publish an event and collect RSVPs without asking guests to create an account -- organiser shares a link, guest answers in under a minute, organiser sees who is coming at a glance.

### REQ-SCOPE · approved · source: requirements:scope

Delivery scope is 'lightweight', version 1 of the requirements. Scope covers organiser accounts, event CRUD, public RSVP collection, capacity/closing rules and guest-list export; explicitly excludes email sending, payments, multi-organiser teams, recurring events and calendar integrations.

In scope: organiser sign-up/sign-in/sign-out; create event with title, description, future date/time, location and capacity; unique hard-to-guess public link per event; public event page showing event details only; guest RSVP form (name, email, Yes/No/Maybe, 0-5 extra guests); update an existing RSVP by re-entering the same email; capacity limit refusing new Yes answers with "This event is full"; edit and delete own events, with delete confirming and cascading to RSVPs; 'My events' list sorted upcoming-first with Yes/No/Maybe counts; organiser sees only their own events, guest emails kept private; free product, no billing for organisers or guests; event dates checked in the organiser's local per-event timezone; RSVP updates identified by typed email only, no verification; guest data kept for the event's life, removed when the event is deleted.
Out of scope: sending any email (invitations, reminders, confirmations, password reset); payments, ticketing, teams/multiple organisers per event, recurring events, calendar integrations.

### REQ-FEAT-ACCOUNTS · approved · source: requirements:Sign-in & accounts

Covers organiser account creation, sign-in/sign-out, and protection of organiser-only pages behind a valid session.

- Organiser sign-up: create an account with email and a password of at least 8 characters; refused with a clear message if email format is invalid, password too short, or email already registered; no duplicate account created.
- Sign in and sign out: sign in with email and password to reach the events area; sign out ends the session; incorrect sign-in details are refused without revealing whether the email or the password was wrong.
- Protect organiser pages: organiser pages and data are reachable only with a valid session; anyone not signed in, or whose session has expired, is refused access and directed to sign in again.

### REQ-FEAT-EVENTS · approved · source: requirements:Managing events

Covers creating, editing, deleting and listing an organiser's own events, including the unique public link each event gets.

- Create an event: required title (up to 120 chars), optional description (up to 2000 chars), required location (up to 200 chars), required future date/start time in the event's local timezone; optional capacity accepted only as a whole number 1-1000, empty capacity means unlimited.
- Unique public event link: each created event is assigned its own unique, hard-to-guess public link to share for RSVPs.
- Edit own event: change any field with the same validation rules as creation; valid changes appear on the public page; another organiser's event cannot be viewed or edited.
- Delete own event: delete after confirming; deletion permanently removes the event, its public link and all RSVPs/guest data, and the link no longer opens an event; another organiser's event cannot be deleted.
- My events list: shows only the organiser's own events, sorted upcoming first then past, each showing date, title and counts of Yes/No/Maybe answers; another organiser's events never appear.

### REQ-FEAT-PUBLICPAGE · approved · source: requirements:Public event page

Covers the anonymous, no-sign-in public page a guest sees via the event link.

- View public event page: anyone with a valid link sees title, date, time, location and description, with date/time shown in the event's timezone; no sign-in required. No attendee counts, guest names or emails are shown. An unknown link shows a clear 'event could not be found' message.

### REQ-FEAT-RSVP · approved · source: requirements:Guest RSVP

Covers submitting, updating, capacity-limiting and closing/reopening RSVPs.

- Submit an RSVP: required name, required valid-format email, response of Yes/No/Maybe recorded with answer time; Yes allows 0-5 extra guests, No/Maybe record zero extras; missing or invalid entries refused with a clear message naming the problem.
- Update RSVP by same email: submitting again with an email already used for the event updates the existing RSVP (response, extras, name) instead of creating a second entry; a new email is a separate guest response.
- Enforce capacity on Yes answers: when Yes answers plus their extras reach the event's capacity, a new Yes or an extras increase beyond remaining space is refused with "This event is full"; No and Maybe still accepted; events with no capacity never refuse a Yes.
- Close and reopen RSVPs: organiser can close RSVPs for their event, after which the public page shows "RSVPs are closed" and no new/updated answers are accepted; organiser can reopen while the start time has not yet passed.
- Auto-close after start time: once an event's start time has passed in its timezone, RSVPs are shown as closed and no answer is accepted, without the organiser closing them manually.

### REQ-FEAT-GUESTLIST · approved · source: requirements:Guest list & export

Covers an organiser viewing, filtering and exporting the guest list for their own event.

- View and filter guest list: organiser views each guest's name, email, response, extra guests and answer time, plus a total headcount of Yes answers plus their extras; filterable by response; another organiser's guest list cannot be accessed.
- Export guest list as CSV: organiser downloads the guest list of one of their events as a CSV file containing each guest's name, email, response, extra guests and answer time; the file contains only that event's guests, no data from any other event or organiser.

### REQ-NFR-001 · approved · source: requirements:NFR-001

Performance: the public event page must load in under 2 seconds so guests can read details and respond quickly.

Target: under 2 seconds load time for the public event page.

### REQ-NFR-002 · approved · source: requirements:NFR-002

Usability: event details and RSVP form must be readable and usable on a phone screen as narrow as 360px, without horizontal scrolling.

Target: usable down to 360px wide.

### REQ-NFR-003 · approved · source: requirements:NFR-003

Usability: every refused input must show a clear message naming the field or problem.

Applies to sign-in failures, invalid or missing event fields, and invalid RSVP entries.

### REQ-NFR-004 · approved · source: requirements:NFR-004

Security: organiser passwords must be stored only in hashed form and never kept or shown in plain text.

No plain-text password storage or display anywhere in the system.

### REQ-NFR-005 · approved · source: requirements:NFR-005

Security: organiser pages and data reachable only with a valid session; sign-out ends the session and sessions expire.

A signed-out or expired user cannot reach organiser pages without signing in again.

### REQ-NFR-006 · approved · source: requirements:NFR-006

Security: a failed sign-in must be refused without revealing whether the email or the password was wrong.

Error messaging must not disclose which credential was incorrect.

### REQ-NFR-007 · approved · source: requirements:NFR-007

Security: each event's public link must be unique and hard to guess, since the link is the only protection for the event page.

No sign-in gate exists on the public page, so link unguessability is the sole access control.

### REQ-NFR-008 · approved · source: requirements:NFR-008

Privacy: guest names and emails must be visible only to the owning organiser; never shown on the public page or to another organiser.

No exposure of guest personal data outside the owning organiser's view.

### REQ-NFR-009 · approved · source: requirements:NFR-009

Privacy: an organiser can view, edit, delete and export only their own events and guest lists.

Attempts to reach another organiser's event or guest data are refused.

### REQ-NFR-010 · approved · source: requirements:NFR-010

Maintainability: as the first version of a product intended to grow, code must be built to a clean, maintainable, production-minded quality bar rather than as throwaway demo code.

No specific target metric given beyond this quality bar statement.

### REQ-NFR-011 · approved · source: requirements:NFR-011

Scalability: the product is expected to serve tens to low hundreds of organisers with a handful of events each, and up to about 1000 guests per event, with no high-concurrency load.

Target: up to ~1000 guests per event; tens to low hundreds of organisers.

### REQ-NFR-012 · approved · source: requirements:NFR-012

Privacy (accepted risk): guest RSVP updates are matched solely by the email the guest types, with no verification, since no emails are sent.

Accepted because the hard-to-guess link and private emails keep exposure low.

### REQ-NFR-013 · approved · source: requirements:NFR-013

Compliance (accepted risk): guest personal data is kept for the life of the event and removed only when the organiser deletes the event; no self-service guest data deletion or formal GDPR tooling is included.

This is an accepted risk for this version, flagged for human confirmation on data-protection compliance (e.g. GDPR) before any production launch handling EU guest data.
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start summary -->
**Requirements version:** v1  
**Delivery scope:** lightweight  
**Approved:** 2026-12-09

**Capabilities in scope:** Organiser sign-up, sign-in and sign-out, Create event with title, description, future date/time, location and capacity, Unique hard-to-guess public link per event, Public event page showing event details only, Guest RSVP form: name, email, Yes/No/Maybe and 0-5 extra guests, Update an existing RSVP by re-entering the same email, Capacity limit refusing new Yes answers with "This event is full", Edit and delete own events, with delete confirming and cascading to RSVPs, "My events" list sorted upcoming-first with Yes/No/Maybe counts, Organiser sees only their own events, with guest emails kept private, Free product with no billing for organisers or guests, Event dates checked in the organiser's local per-event timezone, RSVP updates identified by typed email only, with no verification, Guest data kept for the event's life, removed when the event is deleted

**Approved technology stack:**

| Layer | Choice | Rationale |
|---|---|---|
| backend | FastAPI | Your document specifies FastAPI (Python), and it suits this product well: the rules are mostly validation (future date/time, capacity blocking new Yes once Yes+extras reach the cap, same-email-updates-prior-answer, close/reopen). FastAPI's built-in request validation expresses these directly, and it comfortably handles your scale of tens to low hundreds of organisers with no high-concurrency load. CSV export of one event's guest list is a straightforward endpoint. |
| cloud | AWS | AWS is the available option and fits a product meant to grow from a demo: you can start small (a single container for FastAPI, static hosting for the React build, and a managed PostgreSQL instance) and scale later without re-platforming. Managed Postgres means automated backups of organisers' and guests' data from day one, which matters because deleting an event is the only way guest data is removed. |
| database | PostgreSQL | Your document names PostgreSQL, and it's the right fit: events, organisers and RSVPs are clearly related records, and your rules need reliable constraints -- one RSVP per email per event (enforcing the 'update, don't duplicate' rule), delete cascading from an event to its RSVPs, and refusing duplicate organiser emails. A unique index and a database transaction give you the capacity check without race conditions. Keeping guest emails private is simpler when they live in one trusted store. |
| frontend | React | Your document names React (TypeScript), and it fits what guests and organisers actually do: a public event page that must load in under 2 seconds and an RSVP form that stays usable on a 360px phone. React's component model lets the same interface adapt cleanly from phone to desktop, and TypeScript catches form-validation mistakes (email format, the 0-5 extras rule, the 120/2000/200 length limits) before they reach a guest. |
<!-- sdlc:auto:end summary -->

<!-- sdlc:auto:start epics -->
## EPIC-001: Organiser Accounts and Access

Organisers create and access their own accounts with email and password. Sign-in and session security are expressed as checkable outcomes (passwords stored hashed, sessions end on sign-out or expiry, signed-out users cannot reach organiser pages). This is the first phase of the delivery order and the foundation for all organiser features.

Assumption (tech stack): delivered as a responsive web app with a React (TypeScript) frontend, FastAPI (Python) backend and PostgreSQL database, usable down to 360px wide.
Assumption (free product): the product is free to use, with no billing of any kind for organisers or guests.
Assumption (no email): password reset by email is out of scope in this version because sending any email is out of scope.

### US-001: Organiser sign-up with email and password

**Priority:** critical

> As a prospective organiser, I want to create an account with my email and a password, so that I can publish events and manage their RSVPs.

| ID | Given | When | Then |
|---|---|---|---|
| AC-001 | I am on the sign-up page | I submit a valid email and a password of at least 8 characters that is not already registered | my account is created, my password is stored only in hashed form, and I am signed in to my organiser area |
| AC-002 | I am on the sign-up page | I submit a password shorter than 8 characters or an invalid email format | sign-up is refused and a clear message explains which field is invalid |
| AC-003 | an account already exists for a given email | I try to sign up with that same email | sign-up is refused with a clear message that the email is already registered, and no second account is created |

### US-002: Organiser sign-in and sign-out

**Priority:** critical

> As a registered organiser, I want to sign in and sign out, so that I can securely access and then leave my events.

| ID | Given | When | Then |
|---|---|---|---|
| AC-004 | I have a registered account | I sign in with my correct email and password | a valid session is started and I reach my events area |
| AC-005 | I enter an incorrect email or password | I attempt to sign in | sign-in is refused with a clear message and no session is started, without revealing whether the email or the password was wrong |
| AC-006 | I am signed in | I sign out | my session ends and I can no longer reach organiser pages without signing in again |

### US-003: Protect organiser pages behind a valid session

**Priority:** critical

> As a organiser, I want my events and guest data reachable only with a valid session, so that no one can view or change my events without signing in.

| ID | Given | When | Then |
|---|---|---|---|
| AC-007 | I am not signed in | I try to open any organiser page or request organiser data directly | access is refused and I am directed to sign in |
| AC-008 | my session has expired | I try to use an organiser page | access is refused and I am asked to sign in again |

## EPIC-002: Event Creation and Management

Organisers create events and manage only their own. Each event has a title, optional description, a future date and start time, a location and an optional capacity, and gets a unique hard-to-guess public link. Organisers can edit or delete their own events and view a 'my events' list. This is part of the first delivery phase.

Assumption (timezone): the event date/time and the 'in the future' check are interpreted in the organiser's local timezone, captured per event and displayed consistently to guests.
Assumption (scale): expected scale is small (tens to low hundreds of organisers, a handful of events each), with no high-concurrency load.

### US-004: Create an event with a unique public link

**Priority:** critical

> As a organiser, I want to create an event with its key details, so that I can share it and collect RSVPs.

| ID | Given | When | Then |
|---|---|---|---|
| AC-009 | I am a signed-in organiser | I submit a title (required, up to 120 characters), an optional description (up to 2000 characters), a required location (up to 200 characters) and a required date and start time that is in the future in my local per-event timezone | the event is created and assigned a unique, hard-to-guess public link |
| AC-010 | I am creating an event | I provide a capacity | it is accepted only as a whole number between 1 and 1000, otherwise the field is refused with a clear message |
| AC-011 | I am creating an event | I leave capacity empty, or submit a date/time in the past, or exceed the length limits, or omit a required field | an empty capacity is accepted as unlimited, while an invalid or missing required field is refused with a clear message naming the field |

### US-005: Edit own event

**Priority:** high

> As a organiser, I want to change the details of an event I created, so that I can correct or update it before or after sharing.

| ID | Given | When | Then |
|---|---|---|---|
| AC-012 | I own an event | I edit any field and save | the same validation rules as creation are applied and valid changes are saved and shown on the public page |
| AC-013 | an event belongs to another organiser | I attempt to view or edit it | the action is refused and the event is not shown to me |

### US-006: Delete own event with confirmation

**Priority:** high

> As a organiser, I want to delete an event I no longer need, so that it is removed along with its RSVP data.

| ID | Given | When | Then |
|---|---|---|---|
| AC-014 | I own an event | I choose to delete it | I am asked to confirm before anything is removed |
| AC-015 | I have confirmed deletion | the delete completes | the event, its public link and all of its RSVPs and guest personal data are permanently removed, and its link no longer opens an event |
| AC-016 | an event belongs to another organiser | I attempt to delete it | the action is refused |

### US-007: My events list with response counts

**Priority:** high

> As a organiser, I want to see a list of my own events with their RSVP counts, so that I can see who is coming at a glance.

| ID | Given | When | Then |
|---|---|---|---|
| AC-017 | I am a signed-in organiser | I open my events list | I see only my own events, sorted upcoming first then past, each showing its date, title and counts of Yes, No and Maybe answers |
| AC-018 | another organiser has events | I view my events list | their events never appear |

## EPIC-003: Public Event Page and Guest RSVP

Guests open a shared link and RSVP without an account. The public page shows only event details and the RSVP form -- no attendee counts, names or emails. Re-submitting with the same email updates the earlier answer. This is the second delivery phase.

Assumption (guest identity): a guest's RSVP is matched for updates solely by the email they type, with no verification, since no emails are sent; the hard-to-guess link and private emails keep exposure low.
Assumption (data protection): guest name and email are retained for the life of the event and removed when the event is deleted; there is no self-service guest data deletion or formal GDPR tooling in this version.

### US-008: View public event page via link

**Priority:** critical

> As a guest with the event link, I want to see the event details, so that I know what I am responding to.

| ID | Given | When | Then |
|---|---|---|---|
| AC-019 | I open a valid event link | the page loads | I see the event title, date, time, location and description, with the date and time shown in the event's per-event timezone, and nothing requires me to sign in |
| AC-020 | I am viewing a public event page | the page renders | no attendee counts, guest names or guest emails are shown anywhere on it |
| AC-021 | I open a link that does not correspond to an existing event | the page loads | I see a clear message that the event could not be found |
| AC-022 | I open the event page on a 360px-wide phone | the page loads | the details and RSVP form are readable and usable without horizontal scrolling |

### US-009: Submit an RSVP

**Priority:** critical

> As a guest, I want to answer the RSVP with my details, so that the organiser knows my response.

| ID | Given | When | Then |
|---|---|---|---|
| AC-023 | the event is open for RSVPs | I submit a required name, a required valid-format email and a response of Yes, No or Maybe | my RSVP is recorded with its answer time |
| AC-024 | I choose Yes | I set extra guests | a whole number from 0 to 5 is accepted; choosing No or Maybe records 0 extra guests and does not offer the extras field |
| AC-025 | I omit my name, enter an invalid email, or select no response | I try to submit | the RSVP is refused with a clear message naming the problem |

### US-010: Update my RSVP by re-entering the same email

**Priority:** high

> As a guest who already responded, I want to change my answer by submitting again with the same email, so that my latest response replaces the old one.

| ID | Given | When | Then |
|---|---|---|---|
| AC-026 | I previously submitted an RSVP for this event | I submit again using the same email address | my existing RSVP is updated to the new response, extras and name, rather than creating a second entry |
| AC-027 | I submit with an email not used before on this event | the RSVP is recorded | it is treated as a new separate guest response |

## EPIC-004: Capacity and RSVP Closing

Capacity limits new Yes answers, and organisers can close and reopen RSVPs; RSVPs also auto-close once the start time passes. This completes the second delivery phase.

Assumption (timezone): the auto-close check uses the event's per-event timezone (the organiser's local time).

### US-011: Enforce capacity on Yes answers

**Priority:** high

> As a guest, I want to be told when the event is full, so that I understand why a Yes cannot be accepted.

| ID | Given | When | Then |
|---|---|---|---|
| AC-028 | an event has a capacity and the total of Yes answers plus their extra guests has reached it | I try to submit a new Yes (or increase extras beyond the remaining space) | the Yes is refused with the message "This event is full" |
| AC-029 | the event is full | I submit a No or Maybe | the response is still accepted |
| AC-030 | an event has no capacity set | any number of Yes answers is submitted | no Yes is ever refused for capacity |

### US-012: Close and reopen RSVPs manually

**Priority:** high

> As a organiser, I want to close and reopen RSVPs for my event, so that I control when guests can respond.

| ID | Given | When | Then |
|---|---|---|---|
| AC-031 | I own an open event | I close its RSVPs | the public page shows "RSVPs are closed" and no new or updated answers are accepted |
| AC-032 | I own a closed event whose start time has not passed | I reopen its RSVPs | guests can submit and update answers again |

### US-013: Auto-close RSVPs after start time

**Priority:** medium

> As a organiser, I want RSVPs to close automatically once the event has started, so that I do not get answers after it is too late.

| ID | Given | When | Then |
|---|---|---|---|
| AC-033 | an event's start time has passed in its per-event timezone | a guest opens the event link | RSVPs are shown as closed and no answer is accepted, without the organiser having to close them manually |

## EPIC-005: Guest List and CSV Export

Organisers view and filter the guest list for their own events, see a total headcount, and export one event's list as CSV. Guest emails remain visible only to the owning organiser and never appear publicly. This is the third delivery phase.

### US-014: View and filter the guest list

**Priority:** high

> As a organiser, I want to see the guest list for my event, so that I know who is coming and how many.

| ID | Given | When | Then |
|---|---|---|---|
| AC-034 | I own an event with responses | I open its guest list | I see each guest's name, email, response, extra guests and answer time, plus a total headcount of Yes answers plus their extra guests |
| AC-035 | I am viewing a guest list | I filter by response (Yes, No or Maybe) | only matching guests are shown and the view updates accordingly |
| AC-036 | an event belongs to another organiser | I attempt to view its guest list | access is refused and no guest emails are exposed to me |

### US-015: Export guest list as CSV

**Priority:** medium

> As a organiser, I want to download my event's guest list as a CSV file, so that I can use it outside the app.

| ID | Given | When | Then |
|---|---|---|---|
| AC-037 | I own an event with responses | I export its guest list | a CSV file downloads containing each guest's name, email, response, extra guests and answer time for that one event |
| AC-038 | I export a guest list | the file is produced | it contains only guests of that event and no data from any other organiser's events |
<!-- sdlc:auto:end epics -->
