# Planning document — Travel Itinerary Planning & Booking API

## Overview

A Django REST Framework API for planning and booking trips. Six apps split the
domain: `accounts`, `destinations`, `itineraries`, `bookings`, `reviews`,
`budgets`. Auth is JWT; most data is scoped to the logged-in user. 12 models in
all, including an `ActivityLog` audit trail.

## ERD

Rendered diagram: [erd.svg](erd.svg). Relationship summary:

```mermaid
erDiagram
    USER ||--o{ ITINERARY : owns
    USER ||--o{ COLLABORATION : "collaborates via"
    USER ||--o{ BOOKING : makes
    USER ||--o{ REVIEW : writes
    USER ||--o{ ACTIVITYLOG : "acts, logged in"
    DESTINATION ||--o{ ITINERARY : "planned for"
    DESTINATION ||--o{ ACCOMMODATION : has
    DESTINATION ||--o{ ACTIVITY : has
    ITINERARY ||--o{ COLLABORATION : "shared through"
    ITINERARY ||--o{ DAILYPLAN : "broken into"
    ITINERARY ||--o{ BOOKING : contains
    ITINERARY ||--|| BUDGET : "has one"
    ITINERARY ||--o{ EXPENSE : logs
    ITINERARY ||--o{ ACTIVITYLOG : "changes logged in"
    ACCOMMODATION ||--o{ BOOKING : "booked as"
    ACTIVITY ||--o{ BOOKING : "booked as"
    DAILYPLAN }o--o{ ACTIVITY : includes
```

Relationship types: OneToOne (Budget↔Itinerary), ForeignKey (~16), ManyToMany
(collaborators via Collaboration, daily-plan activities), plus the Collaboration
through model carrying a role.

## API endpoints (versioned under `/api/v1/`)

| Method(s) | Path | Purpose |
|-----------|------|---------|
| POST | `accounts/register/` \| `login/` | Get JWT tokens |
| POST | `accounts/token/refresh/` | Refresh access token |
| GET/PUT | `accounts/profile/` | View / edit profile |
| POST | `accounts/password/change/` | Change password (logged in) |
| POST | `accounts/password/reset/` \| `reset/confirm/` | Email-based reset (token never returned) |
| GET | `destinations/` \| `{id}/` \| `search/` \| `country/{name}/` | Browse destinations |
| GET/POST/PUT/PATCH/DELETE | `itineraries/` \| `{id}/` | Trip CRUD |
| POST/GET | `itineraries/{id}/duplicate/` \| `share/` \| `upcoming/` | Trip actions |
| GET | `itineraries/{id}/report/` | Trip summary report |
| CRUD | `bookings/`, `reviews/`, `expenses/` | Manage sub-resources |
| POST | `bookings/{id}/confirm/` \| `cancel/` \| `bulk-update/` | Booking actions |
| GET | `analytics/` \| `budget_summary/` \| `destination_preferences/` | Stats |
| GET | `activity-logs/` | Read-only audit trail (own actions) |

## Authentication flow

```
Register/Login ──> {access, refresh} tokens
      │
      ├─ access token (1h)  ──> Authorization: Bearer <access>  ──> protected endpoints
      └─ refresh token (7d) ──> POST token/refresh/ ──> new access token

Password reset ──> POST reset/ (email only) ──> link emailed ──> POST reset/confirm/
```

## Permission matrix

| Action | Anonymous | Authenticated | Owner | Collaborator (editor/admin) | Collaborator (viewer) |
|--------|-----------|---------------|-------|------------------------------|-----------------------|
| Browse destinations | ✗ | ✓ | ✓ | ✓ | ✓ |
| Read a shared trip | ✗ | own only | ✓ | ✓ | ✓ |
| Create a trip | ✗ | ✓ | — | — | — |
| Edit / duplicate a trip | ✗ | ✗ | ✓ | ✓ | ✗ |
| Delete / share a trip | ✗ | ✗ | ✓ | ✗ | ✗ |
| Manage a booking | ✗ | own only | ✓ | — | — |
| Add an expense | ✗ | own trips only | ✓ | ✗ | ✗ |
| Edit a review | read only | own only | author | — | — |

Enforced by custom permission classes (`IsTripOwner`,
`IsTripOwnerOrCollaborator`, `CanEditItinerary`, `IsBookingOwner`,
`IsAuthorOrReadOnly`) plus per-action `get_permissions` and ownership checks on
create.

## URL structure

- Everything under `/api/v1/` (versioning).
- ViewSets registered on a `DefaultRouter`; each app also has a namespaced
  `urls.py` for its function/class views. `budgets/urls.py` is intentionally
  empty — budgets and expenses are served entirely by their router ViewSets.
- App routes are included before the router so paths like `itineraries/search/`
  aren't mistaken for `itineraries/<pk>/`.
- Nested routes: `destinations/{id}/reviews/`,
  `itineraries/{id}/collaborators/{user_id}/`.

## Cross-cutting behaviour

- A `post_save` signal (`itineraries/signals.py`) auto-creates each trip's
  `Budget` and writes `ActivityLog` entries — one shared place, so every create
  path stays consistent.
- Password-reset tokens are emailed, never returned by the API.

## Testing strategy

`pytest` + `pytest-django`, 65 tests, ~91% coverage:

- **Models** — properties, `clean()` validation (including DailyPlan dates), `__str__`.
- **Serializers** — field/object validation in isolation.
- **Views** — CRUD, custom actions, ownership scoping, pagination and filtering.
- **Auth** — register, login, token access, password change, and the full
  email-based reset flow (asserting the token is not leaked).
- **Permissions** — each custom class directly, plus endpoint tests for
  forbidden collaborator/viewer writes and expense-ownership checks.
- **Uploads** — image size and type validators.

Factory helpers build test data; each test runs in its own transaction against a
separate test database.
