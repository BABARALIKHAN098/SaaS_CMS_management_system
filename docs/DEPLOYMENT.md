# Student Portal production deployment

The browser runs a Next.js App Router frontend. FastAPI serves the versioned JSON API and protected downloads. PostgreSQL 16 stores tenant data and PDF bytes. Alembic changes the schema. Authentication keeps the short-lived access token in browser memory and rotates the refresh token through a host-scoped HttpOnly cookie.

## Configuration

Set the backend variables through the deployment environment or secret manager.

| Variable | Value |
| --- | --- |
| `APP_ENVIRONMENT` | `production` |
| `DATABASE_URL` | PostgreSQL connection URL using an application role and the database host's required TLS settings. Use a database without demo records. |
| `SECRET_KEY` | A unique random value with at least 32 bytes. Existing refresh sessions may need to sign in again if it changes. |
| `ALLOWED_ORIGINS` | Comma-separated exact HTTPS frontend origins, without paths or trailing slashes. |
| `RATE_LIMIT_ATTEMPTS`, `RATE_LIMIT_WINDOW_SECONDS` | Keep the defaults of five attempts and 60 seconds unless deployment testing justifies a change. |
| `NEXT_PUBLIC_API_URL` | HTTPS API origin for the frontend build and runtime. |
| `NEXT_PUBLIC_TENANT_SLUG` | Optional fallback slug for a single-tenant frontend. Tenant subdomains select the tenant normally. |

From `backend`, install the package and migrate with the deployment database role before serving traffic. Use one Uvicorn worker for this initial deployment because the login limiter is process-local.

```bash
python -m pip install .
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log --log-config production-logging.json
```

From `frontend`, build with the public API origin set, then start the production build.

```bash
npm ci
npm run build
npm run start
```

Route HTTPS traffic to the frontend and API through your reverse proxy. Accept forwarded headers only from the proxy, and configure its access log to omit client addresses, raw paths, query strings, cookies, and authorization headers. The backend app logs request IDs, route templates, methods, response codes, and exception class names. The production frontend issues a fresh script nonce per rendered response. Avoid edge-caching its rendered HTML. [Next.js CSP guide](https://nextjs.org/docs/app/guides/content-security-policy)

Use `GET /api/v1/health` for backend liveness, `GET /api/v1/health/ready` for database readiness, and `GET /login` for frontend health.

## Back up and restore

PostgreSQL contains the assignment briefs, submitted PDFs, and course material PDFs. A backup of this database includes the files and their metadata. Keep backups encrypted, access-controlled, and subject to the institution's retention policy.

Run the PostgreSQL 16 tools using an authorised backup connection. Set `PORTAL_BACKUP_DSN` and `PORTAL_RESTORE_DSN` via the deployment secret store. Point the restore DSN at an empty, isolated database.

```bash
pg_dump --format=custom --no-owner --no-acl --file=student-portal.dump "$PORTAL_BACKUP_DSN"
pg_restore --exit-on-error --no-owner --no-acl --dbname="$PORTAL_RESTORE_DSN" student-portal.dump
```

Confirm the restored schema revision and compare row counts before pointing an application instance at the restore. Verify a protected PDF download with an authorised test student. CI rehearses the restore with both demo tenants and compares counts and PDF checksums for briefs, submissions, and course materials. [PostgreSQL backup and restore guide](https://www.postgresql.org/docs/16/backup-dump.html)

## Release checks and limitations

- Run the full CI suite against a clean revision. The suite includes the tenant and student isolation mutation proofs, PostgreSQL query plans, the demo restore, and a production browser smoke test.
- With the isolated demo API running locally, run `python -m app.scripts.portal_load` from `backend` to repeat the four-route load check. It prints request counts and p95 latency for dashboard, attendance, assignments, and grades.
- The login limiter is process-local. A multi-worker deployment requires a shared limiter or equivalent trusted gateway control.
- Staff workflows and data entry are represented by fictional fixtures. Portal scope is described in the README.
- Release verification is against a seeded environment. A public deployment requires the institution's HTTPS endpoints, managed secrets, backup scheduling, operational monitoring, and deployment credentials.
