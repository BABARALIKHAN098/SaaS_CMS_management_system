# Campus Student Portal

A foundation for a fictional, multi-tenant university Student Portal. This slice includes the FastAPI health check, Next.js home page, PostgreSQL schema and migrations, tenant-scoped repository base, deterministic demo data, and CI. Authentication flows and product pages are intentionally not implemented.

## Prerequisites

- Docker Desktop with Docker Compose
- Git

For running tools outside containers, use Python 3.12 and Node.js 22.

## Start the stack

From the repository root in PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Compose starts PostgreSQL 16, applies the Alembic migration, then starts the reloading FastAPI backend and Next.js development server. Open <http://localhost:3000>; the home page displays the backend health status and version. The API health check is at <http://localhost:8000/api/v1/health>.

The credentials and secret in `.env.example` are local-development placeholders only. Do not use them outside a local demo.

## Demo sign-in

After seeding, the demo users use their registration number as username and `DEMO_PASSWORD` as password. Examples:

- Tenant: `demo-a`
- Username: `A-FIC-001`
- Password: value of `DEMO_PASSWORD` (`demo-only-change-me` in `.env.example`)

Sign in:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/login -ContentType application/json -Body '{"tenant_slug":"demo-a","username":"A-FIC-001","password":"demo-only-change-me"}'
```

Use the returned access token with `Authorization: Bearer <token>` to call `GET /api/v1/me`. Refresh uses `POST /api/v1/auth/refresh` with `{"refresh_token":"..."}`; logout uses `POST /api/v1/auth/logout` with the same body.

## Migrations and demo data

Migrations are managed exclusively by Alembic. Compose upgrades the database at backend startup. To run migrations manually:

```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend alembic downgrade base
```

Rebuild the fictional demo dataset at any time with:

```powershell
docker compose exec backend python -m app.scripts.seed
```

The seed command wipes and recreates both demo tenants. It uses `DEMO_PASSWORD` from the environment, hashes it with Argon2, and uses stable IDs for repeatable records.

## Tests and checks

```powershell
docker compose exec backend ruff check app tests migrations
docker compose exec backend pytest
docker compose exec frontend npm run lint
docker compose exec frontend npm run type-check
```

Backend tests apply and roll back the Alembic migration on an isolated SQLite database. CI also applies and rolls back the migration against PostgreSQL 16.
