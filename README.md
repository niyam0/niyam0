# Niyam0

A FastAPI backend skeleton with a Rails-style project layout. It ships with everything a new service needs wired up and tested: PostgreSQL via SQLAlchemy and Alembic, background jobs with Celery and Redis (including a Beat scheduler), JWT authentication, Redis-backed rate limiting, and structured logging. A small `User` resource demonstrates how the pieces fit together.

The folder structure follows the `niyam` project, and the generic framework base comes from `ForgeAPI`. No domain-specific code is included.

## Contents

- [Stack](#stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [CLI (`manage.py`)](#cli-managepy)
- [API reference](#api-reference)
- [Architecture](#architecture)
- [Database and migrations](#database-and-migrations)
- [Background jobs](#background-jobs)
- [Testing](#testing)
- [Adding a feature](#adding-a-feature)
- [Troubleshooting](#troubleshooting)

## Stack

| Concern | Technology |
| --- | --- |
| Web framework | FastAPI, Uvicorn |
| Database | PostgreSQL, SQLAlchemy 2.0, Alembic (SQLite works for tests) |
| Background jobs | Celery 5 with Redis broker, Celery Beat for schedules |
| Auth | JWT access and refresh tokens (python-jose), PBKDF2-SHA256 password hashing (passlib) |
| Rate limiting | Redis sliding window (atomic Lua script), per user or per IP |
| Validation | Pydantic 2, pydantic-settings |
| Tests | pytest, httpx / FastAPI TestClient |

Requires **Python 3.11 or 3.12**. The pinned dependencies do not build on Python 3.13+.

## Project structure

```
main.py                  App factory, middleware stack, /health endpoint
manage.py                Management CLI (server, db, generators, worker, scheduler)
alembic.ini              Alembic config

config/
  settings.py            Environment-driven settings (pydantic-settings)
  database.py            Engine, SessionLocal, Base, get_db dependency
  database_yml.py        Builds the DB URL from database.yml (DATABASE_URL overrides)
  database.yml(.example) Per-environment DB connection settings
  routes.py              All route definitions (resources(), namespace(), draw_routes())
  celery.py              Celery app, queues, auto-import of app/jobs/*_job.py
  schedule.py            Celery Beat schedule: the single place for periodic jobs
  logging_setup.py       Shared log format for web, worker and beat

app/
  controllers/           HTTP layer: base_controller (before/after actions) + concerns
  models/                SQLAlchemy models: base_model (callbacks, find/where/create) + concerns
  services/              Business logic returning success()/failure() results
  jobs/                  Celery tasks (files must end in _job.py)
  middleware/            auth, rate_limit, logging
  helpers/               jwt, password, logger, rate_limit, response, task_dispatch
  schemas/               Pydantic schemas (pagination meta lives here)
  http/                  Extra non-controller routes (placeholder)

db/
  migrations/versions/   Alembic revisions
  seeds.py               Idempotent seed data

tests/                   pytest suite (in-memory SQLite, rate limiting disabled)
storage/                 Local file storage (contents gitignored)
```

## Getting started

Prerequisites: Python 3.12 (or 3.11), PostgreSQL, and Redis (Redis is only needed for the worker, Beat and rate limiting).

```bash
# 1. Create a virtualenv and install dependencies
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
cp config/database.yml.example config/database.yml   # or set DATABASE_URL in .env

# 3. Create the database, migrate and seed
createdb niyam0_development
python manage.py db migrate
python manage.py db seed

# 4. Run the API
python manage.py runserver        # http://localhost:8000  (docs at /docs)
```

In separate terminals, start the background processes:

```bash
python manage.py worker           # Celery worker
python manage.py scheduler        # Celery Beat
```

Check it is up: `curl http://localhost:8000/health` returns `{"status":"ok","app":"Niyam0"}`.

The seed creates an admin user, `admin@example.com`. Its password is read from `SEED_ADMIN_PASSWORD` (default `changeme123`). Change it before using this anywhere real.

## Configuration

Settings load from environment variables or `.env` (see `config/settings.py`). Copy `.env.example` as a starting point. `.env` is gitignored.

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_NAME` | `Niyam0` | App title |
| `APP_ENV` | `development` | `development`, `staging` or `production`; selects the `database.yml` section |
| `DEBUG` | `true` | Enables `/docs`, `/redoc`, open CORS and SQL echo in development |
| `SECRET_KEY` | placeholder | **Change in production** |
| `DATABASE_URL` | built from `database.yml` | Overrides `database.yml` when set |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | `10`, `20` | Connection pool (Postgres only) |
| `JWT_SECRET_KEY` | placeholder | **Change in production** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `REDIS_URL` | `redis://localhost:6379/0` | General Redis, also the rate limiter default |
| `CELERY_BROKER_URL` | `redis://localhost:6379/2` | Celery broker |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/2` | Celery results |
| `RATE_LIMIT_ENABLED` | `true` | Toggle rate limiting |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `100` | Requests per window per user or IP |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Window size |
| `RATE_LIMIT_REDIS_URL` | empty | Falls back to `REDIS_URL` |
| `RATE_LIMIT_FAIL_OPEN` | `true` | If Redis is down: allow requests (`true`) or return 429 (`false`) |
| `LOG_LEVEL`, `LOG_COLOR`, `LOG_SQL` | `INFO`, `true`, `false` | Logging behavior |
| `DEFAULT_PAGE_SIZE`, `MAX_PAGE_SIZE` | `20`, `100` | Pagination limits |

Database connection precedence: `DATABASE_URL` env var, then the `config/database.yml` section for `APP_ENV`.

## CLI (`manage.py`)

| Command | Description |
| --- | --- |
| `python manage.py runserver [--host] [--port]` | Uvicorn with reload |
| `python manage.py db migrate` | `alembic upgrade head` |
| `python manage.py db rollback [--step N] [--to REV]` | Roll back migrations |
| `python manage.py db status` / `history` | Current revision / full history |
| `python manage.py db seed` | Run `db/seeds.py` |
| `python manage.py db reset` | Downgrade to base, upgrade, then seed (destructive) |
| `python manage.py generate migration\|model\|controller\|service\|job NAME` | Scaffold files |
| `python manage.py routes` | List registered routes |
| `python manage.py worker [--queue default]` | Celery worker |
| `python manage.py scheduler` | Celery Beat |
| `python manage.py shell` | Python REPL with a DB session and all models |

## API reference

Interactive docs are at `/docs` and `/redoc` when `DEBUG=true`.

All responses use a common envelope:

```json
{ "success": true, "data": { }, "meta": { } }
{ "success": false, "error": "message", "code": 401 }
```

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| GET | `/health` | none | Liveness check |
| POST | `/api/v1/auth/register` | none | Create a user; body `{email, password (min 8), name?}`; returns user and tokens; queues a welcome email |
| POST | `/api/v1/auth/login` | none | Body `{email, password}`; returns user and tokens |
| POST | `/api/v1/auth/refresh` | none | Body `{refresh_token}`; returns new tokens |
| GET | `/api/v1/auth/me` | Bearer | Current user |
| GET | `/api/v1/users` | admin | Paginated list; query `page`, `per_page` |
| GET | `/api/v1/users/{id}` | owner or admin | Fetch a user |
| PUT | `/api/v1/users/{id}` | owner or admin | Update `name`; admins may also set `role` and `active` |
| DELETE | `/api/v1/users/{id}` | admin | Delete a user |

Authenticated requests send `Authorization: Bearer <access_token>`. Status codes: 401 not authenticated or bad credentials, 403 insufficient permission, 404 not found, 422 validation failure, 429 rate limited.

Example:

```bash
curl -X POST localhost:8000/api/v1/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"password123","name":"Me"}'
```

## Architecture

**Request flow.** Middleware runs in this order on the way in: Auth (decodes the JWT into `request.state.current_user`), then RateLimit, then Logging, then the route. Routes are declared in `config/routes.py` and dispatch to a controller class.

**Controllers** subclass `BaseController` and get `params`, `render_json`, `render_error`, and Rails-style `@before_action(only=[...])` filters. Mix in `Authenticatable` (`authenticate_user`, `require_admin`, `require_owner`) and `Paginatable` (`paginate`). An `HTTPException` raised in a filter or action is returned in the standard error envelope.

**Services** subclass `BaseService` and return `self.success(data)` or `self.failure(error)`, which keeps business logic out of controllers.

**Models** subclass `BaseModel`, which provides `save`, `update`, `destroy`, `find`, `find_by`, `where`, `all`, `create`, `to_dict` and lifecycle callbacks (`@before_save`, `@after_save`, `@after_create`, `@before_destroy`, `@after_destroy`). Concerns: `Timestampable`, `SoftDeletable`, `Sluggable`.

**Rate limiting.** Applies to paths under `/api/`. The key is the JWT subject when authenticated, otherwise the client IP (honoring `X-Forwarded-For`). Responses include `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After` on 429. `/health`, docs and OpenAPI paths are exempt.

**Logging.** One shared formatter for web, worker and Beat (`config/logging_setup.py`). Use `from app.helpers.logger import get_logger`. Do not attach handlers elsewhere.

## Database and migrations

Connection settings live in `config/database.yml` (per environment) or `DATABASE_URL`. The Alembic environment reads the same URL and the metadata from `config/database.py`.

```bash
python manage.py generate migration add_posts     # creates db/migrations/versions/<timestamp>_add_posts.py
python manage.py db migrate
python manage.py db rollback                      # one step back
```

Models must be imported in `app/models/__init__.py` so Alembic and `create_all` can see them. The initial migration creates the `users` table with a unique index on `email`.

## Background jobs

Celery is configured in `config/celery.py` with four queues: `default`, `mailers`, `critical`, `low_priority`. Any file in `app/jobs/` ending in `_job.py` is auto-imported so its tasks register.

- `niyam0.send_welcome_email` runs on the `mailers` queue after registration. It currently only logs; plug in a real mailer.
- `niyam0.heartbeat` is a periodic example, scheduled hourly in `config/schedule.py`.

Enqueue from code with `dispatch_celery_task(task, queue="mailers", **kwargs)` (`app/helpers/task_dispatch.py`), which can fall back to inline execution if the broker is unreachable. To add a periodic job, create the task, then add a `beat_entry(...)` in `config/schedule.py` and restart Beat. Keep all schedules in that one file.

## Testing

```bash
pytest
```

Tests run against in-memory SQLite with rate limiting disabled and Redis mocked where needed, so no external services are required. Fixtures are in `tests/conftest.py` (`db`, `client`). To use another database, set `TEST_DATABASE_URL`.

## Adding a feature

```bash
python manage.py generate model post
python manage.py generate controller posts
python manage.py generate service post
python manage.py generate migration create_posts
```

Then: import the model in `app/models/__init__.py`, fill in the migration, and register routes in `config/routes.py`:

```python
with namespace(app, "/api/v1") as router:
    resources(router, "/posts", PostsController, only=["index", "show", "create"])
```

## Troubleshooting

- **`pydantic-core` fails to build:** use Python 3.11 or 3.12.
- **`connection refused` on startup or migrate:** check PostgreSQL is running and `config/database.yml` or `DATABASE_URL` is correct.
- **Rate limiter logs Redis errors:** start Redis, or set `RATE_LIMIT_ENABLED=false` locally. With `RATE_LIMIT_FAIL_OPEN=true` requests still pass.
- **Tasks stay queued:** run `python manage.py worker` and confirm `CELERY_BROKER_URL` points at a live Redis.
- **Docs missing at `/docs`:** they are only served when `DEBUG=true`.

## Credits

Layout derived from the `niyam` project; framework base from `ForgeAPI`.
