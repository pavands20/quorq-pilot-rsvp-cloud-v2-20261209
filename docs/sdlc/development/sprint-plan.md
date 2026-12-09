# Sprint Plan

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start sprints -->
## Sprint 1: Sprint 1

Organiser sign-up/sign-in/session protection and event creation with a public link

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-001 | Story | Organiser sign-up with email and password | 5 | backend-agent | — |
| US-002 | Story | Organiser sign-in and sign-out | 3 | backend-agent | US-001 |
| US-003 | Story | Protect organiser pages behind a valid session | 3 | security-agent | US-002 |
| US-004 | Story | Create an event with a unique public link | 8 | backend-agent | US-002, US-003 |
| ↳ US-004-T1 | Task | Add events table migration | — | backend-agent | — |
| ↳ US-004-T2 | Task | Implement POST /events endpoint | — | backend-agent | — |
| ↳ US-004-T3 | Task | Build event creation form | — | frontend-agent | — |
| ↳ US-004-T4 | Task | Add validation test suite for event creation | — | qa-agent | — |

## Sprint 2: Sprint 2

Edit/delete own events, my-events list, public event page, and manual close/reopen of RSVPs

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-005 | Story | Edit own event | 3 | backend-agent | US-004 |
| US-006 | Story | Delete own event with confirmation | 3 | backend-agent | US-004 |
| US-007 | Story | My events list with response counts | 5 | frontend-agent | US-004 |
| US-008 | Story | View public event page via link | 5 | frontend-agent | US-004 |
| US-012 | Story | Close and reopen RSVPs manually | 3 | backend-agent | US-004 |

## Sprint 3: Sprint 3

Guest RSVP submission and updates, capacity enforcement, auto-close, and the organiser guest list view

Capacity: 20 points · Committed: 20

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-009 | Story | Submit an RSVP | 5 | backend-agent | US-008 |
| US-010 | Story | Update my RSVP by re-entering the same email | 3 | backend-agent | US-009 |
| US-011 | Story | Enforce capacity on Yes answers | 5 | backend-agent | US-009 |
| US-013 | Story | Auto-close RSVPs after start time | 2 | backend-agent | US-012 |
| US-014 | Story | View and filter the guest list | 5 | frontend-agent | US-004, US-009 |

## Sprint 4: Sprint 4

CSV export of the guest list

Capacity: 20 points · Committed: 3

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-015 | Story | Export guest list as CSV | 3 | backend-agent | US-014 |

## Unscheduled

_Nothing unscheduled._
<!-- sdlc:auto:end sprints -->
