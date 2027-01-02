# Campus Student Portal

A fictional, multi-tenant university Student Portal with student authentication, tenant-isolated student data endpoints, deterministic demo data, and CI. The approved scope includes courses and course resources, attendance, timetable, exams, assignments, grades, fees, events, announcements, notifications, Student Services, and Academic Calendar.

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

Use the returned access token with `Authorization: Bearer <token>` to call the student endpoints:

- `GET /api/v1/me` — own profile and tenant timezone
- `GET /api/v1/me/enrollments` — current-term enrolled courses; filter with `status`, `term_id`, `page`, and `page_size`
- `GET /api/v1/me/enrollments/{id}` — own enrollment detail
- `GET /api/v1/me/attendance` — current-term attendance summaries and the tenant minimum attendance percentage
- `GET /api/v1/me/attendance/{enrollment_id}` — own attendance records; optionally filter with `from_date`, `to_date`, `page`, and `page_size`
- `GET /api/v1/me/theme` — public theme for the signed-in student's university
- `GET /api/v1/me/dashboard` — summary and at-risk courses for the home screen
- `GET /api/v1/me/timetable/week` — weekly classes for the signed-in student's enrolled current-term courses
- `GET /api/v1/me/timetable/day?date=YYYY-MM-DD` — regular and makeup classes for one tenant-timezone date
- `GET /api/v1/me/timetable/makeup?page=1&page_size=20` — upcoming scheduled makeup classes
- `GET /api/v1/me/exams?exam_type=mid_term` — current-term exam datesheet, optionally filtered by mid_term or final_term
- `GET /api/v1/me/assignments?status=pending&course=FIC101&page=1&page_size=20` — filtered and paginated assignments for the signed-in student's active current-term courses
- `GET /api/v1/me/assignments/{assignment_id}` — assignment details and computed status
- `GET /api/v1/me/assignments/{assignment_id}/brief` — ownership-checked PDF brief download
- `POST /api/v1/me/assignments/{assignment_id}/submission` — upload a PDF using multipart field `file`
- `DELETE /api/v1/me/assignments/{assignment_id}/submission` — hard-delete an ungraded submission before its deadline

Example PowerShell calls:

```powershell
$login = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/login -ContentType application/json -Body '{"tenant_slug":"demo-a","username":"A-FIC-001","password":"demo-only-change-me"}'
$headers = @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod -Uri http://localhost:8000/api/v1/me/enrollments -Headers $headers
Invoke-RestMethod -Uri http://localhost:8000/api/v1/me/attendance -Headers $headers
Invoke-RestMethod -Uri http://localhost:8000/api/v1/me/dashboard -Headers $headers
```

Assignment submissions accept PDF content only (independent of filename and MIME type); encrypted, malformed, JavaScript, launch-action, and embedded-file PDFs are rejected. The default upload size is 10 MB per tenant, configurable within 10–20 MB. The backend clock controls opening and deadline checks; upload and delete close at the exact deadline. Upload and delete events are recorded in the tenant audit log. Submission rows and PDF bytes are hard-deleted together. Published assessment marks are available separately in Grades. Student submission downloads are deferred.

The generated OpenAPI documentation at <http://localhost:8000/docs> describes the assignment routes, including the multipart upload contract.

Refresh uses `POST /api/v1/auth/refresh` with `{"refresh_token":"..."}`; logout uses `POST /api/v1/auth/logout` with the same body. Interactive API documentation is available at <http://localhost:8000/docs>.

## Demo frontend tenants

Start the stack with `docker compose up --build`, then open:

- Demo University A: <http://demo-a.localhost:3000/login>
- Demo University B: <http://demo-b.localhost:3000/login>

Demo login credentials:

| Tenant | Username | Password |
| --- | --- | --- |
| demo-a | `A-FIC-001` | `demo-only-change-me` |
| demo-b | `B-FIC-001` | `demo-only-change-me` |

If subdomain resolution is unavailable, set `NEXT_PUBLIC_TENANT_SLUG=demo-a` or `NEXT_PUBLIC_TENANT_SLUG=demo-b` in the frontend environment and open <http://localhost:3000/login>.

## Student portal walkthrough

1. Sign in as `A-FIC-001` on Demo University A.
2. From the dashboard, open **Enrolled Courses**, choose a course, and follow its attendance link.
3. Use **Back to attendance** to open the full attendance summary, then open a course's class records.
4. Open **Assignments** to filter by status or course, review the deadline, download an available brief, and submit or delete/re-upload a PDF before the deadline.
5. Open **Grades and Results**, **Fees and Ledger**, and **Academic Calendar** from the dashboard.
6. Check the course syllabus and PDF, campus announcements, and Help Desk. Use the notifications button to mark the fictional reminder read.
7. Repeat with `B-FIC-001` at the Demo University B URL to verify the separate tenant theme and student data.

The courses and attendance collections show tables on wider screens and cards on screens narrower than 640 pixels. Assignment cards are responsive at all viewport sizes. The top bar shows unread in-portal notices.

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

The seed command wipes and recreates records for the reserved demo-a and demo-b tenants. Use it on an isolated demo database. It uses `DEMO_PASSWORD` from the environment, hashes it with Argon2, and uses stable IDs for repeatable records.

## Tests and checks

```powershell
docker compose exec backend ruff check app tests migrations
docker compose exec backend pytest
docker compose exec frontend npm run lint
docker compose exec frontend npm run type-check
docker compose exec frontend npm test
Set-Location frontend
npx.cmd playwright install chromium
npm.cmd run test:e2e
```

Run the end-to-end commands from the host after `docker compose up --build`; they use the seeded backend and the frontend at `http://localhost:3000`. Backend tests apply and roll back the Alembic migration on an isolated SQLite database. CI also applies and rolls back the migration against PostgreSQL 16.


### Portal appearance

The portal starts in your operating system's light or dark appearance. After signing in, use **Dark mode** in the top bar to change it. Once saved while signed in, the choice follows the account across devices.

Start the frontend with `npm run dev` and open `http://localhost:3000/design` for the local component gallery. Use **Dark preview** to inspect its dark appearance.

With the fictional demo backend running, set `SPEC08_VISUALS=1` before running `npm run test:e2e` to capture the two-tenant viewport matrix. Playwright saves PNGs under `frontend/test-results`.

See [the design system](docs/DESIGN.md) for the shared tokens and tenant branding.

## Student grades and results

Use the Grades and Results tile to open current-term courses and their published assessment marks. The Results page shows completed-term and semester GPA, both CGPA figures, and classmate aggregates when the configured cohort minimum is met.

- `GET /api/v1/me/grades`
- `GET /api/v1/me/grades/{enrollment_id}`
- `GET /api/v1/me/results`

## Student fees and ledger

Open Fees and Ledger from the dashboard for the current balance and dated account entries. Date filters select which entries appear. The running balance on an entry still includes preceding activity.

- `GET /api/v1/me/fees/summary`
- `GET /api/v1/me/fees/ledger`

## Campus events and notices

Open Events for the upcoming and past schedules and Announcements for notices targeted to your account. The top bar shows unread in-portal notifications.

- `GET /api/v1/me/events`
- `GET /api/v1/me/events/{event_id}`
- `GET /api/v1/me/announcements`
- `GET /api/v1/me/notifications`
- `POST /api/v1/me/notifications/{notification_id}/read`

## Student services

Use Help Desk to open a ticket and reply to an open thread. Library Search finds titles, authors, or ISBNs in the tenant catalog. Office Contacts lists the campus offices and their hours.

- `GET /api/v1/me/modules`
- `GET /api/v1/me/help-desk/tickets`, `POST /api/v1/me/help-desk/tickets`
- `GET /api/v1/me/help-desk/tickets/{ticket_id}`
- `POST /api/v1/me/help-desk/tickets/{ticket_id}/messages`
- `GET /api/v1/me/library/search`
- `GET /api/v1/me/contacts`

## Course resources

Open an active enrollment to find its Syllabus, Course Contents, and Online Classes. Files download through the authenticated portal. Meeting links open on the external service.

- `GET /api/v1/me/enrollments/{enrollment_id}/syllabus`
- `GET /api/v1/me/enrollments/{enrollment_id}/contents`
- `GET /api/v1/me/enrollments/{enrollment_id}/contents/{item_id}/file`
- `GET /api/v1/me/enrollments/{enrollment_id}/online-classes`

## Academic calendar and preferences

Open Academic Calendar from the dashboard quick links. Date filters show entries whose dates overlap the selected range. A signed-in student's Dark mode selection follows the account across devices.

- `GET /api/v1/me/calendar`
- `GET /api/v1/me/preferences`
- `PUT /api/v1/me/preferences`

## Architecture and production operations

The Next.js frontend talks to the versioned FastAPI API. Verified session context provides the tenant and student identity for private student operations. The modular backend stores data and PDFs in PostgreSQL 16 with tenant-scoped queries and composite foreign keys.

Service endpoints include `GET /api/v1/health`, `GET /api/v1/health/ready`, and `GET /api/v1/public/tenants/{tenant_slug}/branding`. The complete path and method list is in the generated OpenAPI schema at `/openapi.json`, with interactive docs at `/docs`.

See [production deployment, backups, and recovery](docs/DEPLOYMENT.md) for the deployment configuration and a restore rehearsal. The database backup contains all stored PDFs.

The demo omits staff administration, fee payments, event registration, email and SMS, transcripts, PLO and QEC workflows, and student profile edits.

## Faculty demo

Run the usual migration and seed commands above. On either demo tenant (demo-a or demo-b), sign in as `faculty01`, `faculty02`, `faculty03`, or `faculty04` with the throwaway password configured in `DEMO_PASSWORD`. The first three accounts teach three current sections each. The third assists on the first account's first section. The fourth has no assignments. Visit `/faculty/dashboard` and `/faculty/courses` to explore assigned courses and attendance.

OpenAPI documents the five faculty GET operations under `/api/v1/faculty` at `/docs`. Use `term_id` for a previously assigned term and `page` and `page_size` on a roster.

## Faculty attendance demo

Run `docker compose up --build -d` and wait for the API health check. On an isolated demo database, `docker compose exec backend python -m app.scripts.seed` rebuilds both reserved demo tenants. Use the existing faculty demo password from `DEMO_PASSWORD` and sign in as `faculty01` or `faculty02`. Open **Attendance**, select today's 00:00 UTC makeup meeting and mark the roster. The midnight practice slot makes the demo available on the UTC date the seed runs. Remarks appear on the student attendance page.

For `faculty01`, go back two days to review an automatically marked roster. For `faculty02`, go back one day to review a submitted roster. Go back one to two weeks for a locked class. Before new marks the seed retains 1,100 attendance records and two students below threshold per university. In demo-a, sign in as `A-FIC-001` to check the student view.

The attendance-worker service runs on startup and every 15 minutes. Run a single sweep with `docker compose exec backend python -m app.scripts.attendance_auto_absent --once`. Inspect totals with `docker compose logs attendance-worker`. The defaults allow 24 hours after class end before automatic absence and 24 hours from initial marking to correct it. Existing deployments begin tracking new meetings when migration 0012 runs.

Use `faculty03` to try the shared section as an assistant and `faculty04` for the empty state. The example password in `.env.example` is `demo-only-change-me`. To check the query counts, set `TIMETABLE_POSTGRES_TEST_URL` to a disposable PostgreSQL database where the test account can create a temporary schema and run `pytest -s tests/test_attendance_performance.py` from `backend`. The test also exercises a 150-student roster.

## Faculty grading (Spec 12)

Use the local demo only. `docker compose exec backend python -m app.scripts.seed` rebuilds both fictional tenants and replaces prior demo changes. Start with `docker compose up -d --build` and `docker compose exec backend alembic upgrade head`.

Sign into demo-a as `faculty01` with the configured demo password (development default `demo-only-change-me`). Open Assignments and review FIC202. Review queue has work still to grade, Awaiting release has private grades and Published review shows the closed state. FIC101 has a published midterm and a partially filled final. FIC401 has no students. Use `A-FIC-002` to check student visibility. Use `faculty02` to check unrelated offerings.

For a new assignment save a draft, attach an optional PDF and publish. Students can submit at or after the start time and strictly before the deadline. After the deadline, review downloads, enter grades and publish separately. Enter or Shift+Enter moves through enabled marks fields. Linked assignments require the same total as their assessment. Record absences explicitly in Grading before publishing linked work.

See [confirmed rules](docs/discovery/faculty-grading.md) and [PostgreSQL measurements](docs/grading-performance.md).
