# Niyam0

FastAPI backend skeleton with a Rails-style layout: PostgreSQL (SQLAlchemy + Alembic), Celery + Redis jobs and Beat scheduler, JWT auth, Redis rate limiting, structured logging. Layout follows `niyam`; the generic framework base comes from `ForgeAPI`. No domain code is included.

## Layout
```
main.py              app factory, middleware, /health
manage.py            CLI: runserver, db migrate|rollback|seed|reset, generate, routes, worker, scheduler, shell
config/              settings, database(.yml), routes, celery, schedule (Beat), logging_setup
app/controllers/     controllers (+ concerns: authenticatable, paginatable)
app/models/          SQLAlchemy models (+ concerns: timestampable, soft_deletable, sluggable)
app/services/        service objects      app/jobs/   Celery jobs
app/middleware/      auth, rate limit, logging      app/helpers/   jwt, password, logger, rate_limit, task_dispatch
db/migrations/       Alembic versions     db/seeds.py   idempotent seeds
tests/               pytest (SQLite in memory)
```

## Quick start (Python 3.11 / 3.12)
```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                              # edit values
cp config/database.yml.example config/database.yml  # or set DATABASE_URL in .env
createdb niyam0_development
python manage.py db migrate && python manage.py db seed
python manage.py runserver                        # http://localhost:8000/docs
python manage.py worker                           # Celery worker (needs Redis)
python manage.py scheduler                        # Celery Beat
pytest
```

## API
`POST /api/v1/auth/register|login|refresh`, `GET /api/v1/auth/me`, `GET|PUT|DELETE /api/v1/users[/{id}]`. Seed admin: `admin@example.com` (password from `SEED_ADMIN_PASSWORD`, default `changeme123`; change it).

Add a feature: `python manage.py generate model|controller|service|job <name>`, register routes in `config/routes.py`, import models in `app/models/__init__.py`, schedule jobs in `config/schedule.py`.
