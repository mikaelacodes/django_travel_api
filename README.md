# Travel Itinerary Planning & Booking API

A RESTful API for a travel platform, built with Django and Django REST Framework.
Users can search destinations, build day-by-day itineraries, book accommodations
and activities, track budgets, collaborate with travel companions, and leave
reviews — all secured with JWT authentication and object-level permissions.

## Technologies

- **Django 4.2** + **Django REST Framework** — the API
- **Simple JWT** — token authentication
- **django-filter** — filtering and search
- **drf-spectacular** — OpenAPI schema, Swagger, and ReDoc
- **python-decouple** — environment-based settings
- **Pillow** — image uploads
- **pytest / pytest-django / coverage** — testing
- **SQLite** by default (swap to PostgreSQL via `.env`)

## Getting started

```bash
# 1. clone, then create and activate a virtualenv
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. set up your environment file
cp .env.example .env              # then edit SECRET_KEY etc.

# 4. run migrations
python manage.py migrate

# 5. create an admin user
python manage.py createsuperuser

# 6. run it
python manage.py runserver
```

The API is then at `http://127.0.0.1:8000/`.

### Environment variables (`.env`)

| Variable | What it's for | Default |
|----------|---------------|---------|
| `SECRET_KEY` | Django secret key (required) | — |
| `DEBUG` | Debug mode | `False` |
| `ALLOWED_HOSTS` | Comma-separated hosts | `localhost,127.0.0.1` |
| `DB_ENGINE` / `DB_NAME` … | Database config | SQLite |
| `EMAIL_BACKEND` | Where password-reset emails go | console (prints to terminal) |
| `DEFAULT_FROM_EMAIL` | From address on reset emails | `no-reply@travelapi.local` |
| `PASSWORD_RESET_URL` | Base link used in reset emails | `http://localhost:8000/reset-password` |

The `.env` file and `db.sqlite3` are gitignored — never commit them. In
development the console email backend just prints reset emails to the terminal;
point `EMAIL_BACKEND` at a real SMTP backend in production.

## Running the tests

```bash
pytest                            # run the suite (65 tests)
# coverage across the apps (currently ~91%)
pytest --cov=accounts --cov=destinations --cov=itineraries \
       --cov=bookings --cov=reviews --cov=budgets --cov=travel_api \
       --cov-report=term-missing
```

## Documentation

With the server running:

- **Swagger UI** — `http://127.0.0.1:8000/api/docs/`
- **ReDoc** — `http://127.0.0.1:8000/api/redoc/`
- **Raw schema** — `http://127.0.0.1:8000/api/schema/`

## Authentication flow

The API uses JWT. Register or log in to get an `access` + `refresh` token pair,
then send the access token as a `Bearer` header on every protected request.

```bash
# register (returns user + tokens)
curl -X POST http://127.0.0.1:8000/api/v1/accounts/register/ \
  -H "Content-Type: application/json" \
  -d '{"username":"maya","email":"maya@example.com","password":"Str0ngPass!23","password2":"Str0ngPass!23"}'

# use the access token on a protected endpoint
curl http://127.0.0.1:8000/api/v1/itineraries/ \
  -H "Authorization: Bearer <access-token>"

# refresh an expired access token
curl -X POST http://127.0.0.1:8000/api/v1/accounts/token/refresh/ \
  -H "Content-Type: application/json" -d '{"refresh":"<refresh-token>"}'
```

**Password reset** is two steps and email-based for security: `POST
accounts/password/reset/` with an email sends a reset link to that inbox (the
token is never returned in the response), and `POST
accounts/password/reset/confirm/` with the emailed `uid` + `token` + a new
password completes it. In dev, the link prints to the server console.

## Key endpoints

All routes are versioned under `/api/v1/`.

| Area | Endpoint | Notes |
|------|----------|-------|
| Auth | `accounts/register/`, `accounts/login/`, `accounts/token/refresh/` | Get / refresh tokens |
| Profile | `accounts/profile/`, `accounts/password/change/` | Manage your account |
| Password reset | `accounts/password/reset/`, `.../reset/confirm/` | Email-based, two-step |
| Destinations | `destinations/` (+ `search/`, `country/<name>/`) | Browse (read-only) |
| Itineraries | `itineraries/` | Full CRUD + `duplicate/`, `upcoming/`, `share/` |
| Bookings | `bookings/` | CRUD + `confirm/`, `cancel/`, `bulk-update/` |
| Reviews | `reviews/` | CRUD, author-only edits |
| Budgets | `budgets/`, `expenses/` | Per-trip budgets and expenses |
| Analytics | `analytics/`, `analytics/budget_summary/` | Cross-trip stats |
| Activity log | `activity-logs/` | Read-only audit trail (your own actions) |

**Who can do what:** a trip's owner has full control. Collaborators are added
with a role — `viewer` (read-only) or `editor`/`admin` (can edit the trip).
Deleting and sharing a trip are owner-only. Bookings, expenses and reviews are
scoped to the user who created them.

## Entity relationship diagram

```mermaid
erDiagram
    USER ||--o{ ITINERARY : owns
    USER ||--o{ COLLABORATION : "collaborates via"
    USER ||--o{ BOOKING : makes
    USER ||--o{ REVIEW : writes
    DESTINATION ||--o{ ITINERARY : "planned for"
    DESTINATION ||--o{ ACCOMMODATION : has
    DESTINATION ||--o{ ACTIVITY : has
    ITINERARY ||--o{ COLLABORATION : "shared through"
    ITINERARY ||--o{ DAILYPLAN : "broken into"
    ITINERARY ||--o{ BOOKING : contains
    ITINERARY ||--|| BUDGET : "has one"
    ITINERARY ||--o{ EXPENSE : logs
    ACCOMMODATION ||--o{ BOOKING : "booked as"
    ACTIVITY ||--o{ BOOKING : "booked as"
    DAILYPLAN }o--o{ ACTIVITY : includes
    USER ||--o{ ACTIVITYLOG : "acts, logged in"
    ITINERARY ||--o{ ACTIVITYLOG : "changes logged in"
```

A rendered version lives at [docs/erd.svg](docs/erd.svg), with the full planning
document (endpoint list, permission matrix, testing strategy) in
[docs/PLANNING.md](docs/PLANNING.md).

## Project structure

```
travel_api/
├── travel_api/      # settings, root urls, pagination
├── accounts/        # custom User model + JWT auth
├── destinations/    # destinations + search/filter
├── itineraries/     # trips, collaborations, daily plans
├── bookings/        # accommodations, activities, bookings
├── reviews/         # ratings and reviews
├── budgets/         # budgets and expenses
├── requirements.txt
├── .env.example
└── manage.py
```

Each app follows Django conventions: `models.py`, `serializers.py`, `views.py`,
`urls.py`, `permissions.py` (where relevant), `filters.py`, and `tests.py`.

## Notes

- `DEBUG` defaults to `False` and the `SECRET_KEY` comes from the environment —
  no secrets in source.
- Password-reset tokens are emailed, never returned by the API.
- Every trip automatically gets a `Budget` the moment it's created, via a
  `post_save` signal in `itineraries/signals.py` — so all creation paths are
  consistent.
- The same signal writes an `ActivityLog` entry when a trip is created, updated
  or deleted, giving a simple audit trail you can read at `activity-logs/`.
- Uploaded images are size- and type-validated (see `travel_api/validators.py`).
