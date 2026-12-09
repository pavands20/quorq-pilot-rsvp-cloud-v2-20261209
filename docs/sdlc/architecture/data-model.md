# Data Model

<!-- sdlc:auto:start entities -->
### organisers

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| email | citext | False | — | False |
| password_hash | text | False | — | False |
| created_at | timestamptz | False | — | False |

### sessions

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| token | text | True | — | False |
| organiser_id | uuid | False | organisers.id | False |
| created_at | timestamptz | False | — | False |
| expires_at | timestamptz | False | — | False |
| revoked_at | timestamptz | False | — | True |

### events

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| organiser_id | uuid | False | organisers.id | False |
| public_token | text | False | — | False |
| title | varchar(120) | False | — | False |
| description | varchar(2000) | False | — | True |
| location | varchar(200) | False | — | False |
| start_at | timestamptz | False | — | False |
| timezone | text | False | — | False |
| capacity | integer | False | — | True |
| rsvps_closed | boolean | False | — | False |
| created_at | timestamptz | False | — | False |
| updated_at | timestamptz | False | — | False |

### rsvps

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| event_id | uuid | False | events.id | False |
| name | varchar(200) | False | — | False |
| email | citext | False | — | False |
| response | varchar(5) | False | — | False |
| extra_guests | integer | False | — | False |
| answered_at | timestamptz | False | — | False |
<!-- sdlc:auto:end entities -->

<!-- sdlc:auto:start relationships -->
| Source | Target | Type |
|---|---|---|
| organisers | events | one-to-many |
| organisers | sessions | one-to-many |
| events | rsvps | one-to-many |
<!-- sdlc:auto:end relationships -->

<!-- sdlc:auto:start er-diagram -->
```mermaid
erDiagram
  organisers {
    uuid id PK
    citext email
    text password_hash
    timestamptz created_at
  }
  sessions {
    text token PK
    uuid organiser_id FK
    timestamptz created_at
    timestamptz expires_at
    timestamptz revoked_at
  }
  events {
    uuid id PK
    uuid organiser_id FK
    text public_token
    varchar_120_ title
    varchar_2000_ description
    varchar_200_ location
    timestamptz start_at
    text timezone
    integer capacity
    boolean rsvps_closed
    timestamptz created_at
    timestamptz updated_at
  }
  rsvps {
    uuid id PK
    uuid event_id FK
    varchar_200_ name
    citext email
    varchar_5_ response
    integer extra_guests
    timestamptz answered_at
  }
  organisers ||--o{ events : "one-to-many"
  organisers ||--o{ sessions : "one-to-many"
  events ||--o{ rsvps : "one-to-many"
```
<!-- sdlc:auto:end er-diagram -->
