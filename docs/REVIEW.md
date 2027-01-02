# Review Document: Student Portal (Campus Management SaaS)

This is the living review record for the project. After every spec, one review entry is added at the end. When the coding agent is unsure what was decided, what is allowed, or what the standard is, it must read this document first.

## 1. Standing rules for every spec

- Branch rule: before writing any code, make sure main is clean and up to date, then create a new branch for that spec, named like spec-04-frontend-foundation. All commits go on that branch only. Never commit directly to main.
- Finishing rule: when every task is done and CI is green, open a pull request into main. Merge only after CI passes on the pull request. Then confirm main and origin/main point to the same commit and the working tree is clean.
- One commit per task, each with a clear message and passing tests.
- Tests first for every security rule. Isolation tests are written before the endpoint code.
- Scope rule: do only what the spec asks. If something is ambiguous, choose the simplest and safest option, record it in DECISIONS.md, and continue.
- Security rules: the tenant and the student always come from the verified token, never from the URL, body, query string or a client header. Another user's record returns 404, never 403. No secrets in git. No tokens or personal data in logs.
- Data rule: all demo data is fictional. No real names, photos or university branding.
- Report rule: every spec ends with a report covering what was built, what the agent decided itself, what was not finished, the exact commands to run it, any required proof, and the commit hash. Then the agent waits for the next spec.

## 2. Fixed decisions

- Architecture: modular monolith. Backend: Python, FastAPI, SQLAlchemy 2, Alembic. Database: PostgreSQL 16. Frontend: Next.js, React, TypeScript strict mode.
- Multi-tenancy: shared database and schema, with tenant_id on every tenant-owned table.
- Tokens: access token for 15 minutes, kept in memory only on the frontend. Refresh token for 7 days, stored hashed in the database, rotating on use, held in an HttpOnly cookie.
- Attendance rule: late counts as present. Leave is excluded from both numerator and denominator. A course with no countable classes shows a null percentage and is never at risk. Exactly at the threshold is not at risk.
- Usernames are registration numbers, unique per tenant.
- The login page uses a public branding endpoint. The protected theme endpoint is used after sign-in.

## 3. Review log

### Spec 01: Project skeleton and foundations

- Status: finished, according to the user. Details to be filled in from the agent's report.
- Branch and commit: to be added.
- Decisions the agent made itself: to be added.
- Open issues: to be added.

### Spec 02: Authentication and tenant security

- Status: finished and committed locally. At the time of the Spec 03 planning, main was two commits ahead of origin/main, so the merge was not confirmed.
- Open issues: push and merge confirmation. Frontend dependency-upgrade changes were uncommitted and had to be committed separately first.
- Decisions the agent made itself: to be added.

### Spec 03: Student data endpoints and dashboard

- Status: plan approved. Implementation not yet started at the time of this entry.
- Review result: the revised plan was approved. It covers test-first work for every route, the query counter on the dashboard, PostgreSQL timing against the 500 millisecond target, EXPLAIN output, and both mutation proofs, one with the tenant filter removed and one with the student ownership check removed.
- Credit: the agent honestly reported that the prerequisites were not yet resolved, instead of claiming they were.
- Evidence still required in the final report: query count output, timing, both mutation failures and restorations, EXPLAIN output, and the CI result on the final commit.
- Open issue: the theme endpoint needs a student token, so the login page needs the public branding endpoint, which is specified in Spec 04.

### Spec 04: Frontend foundation, login and dashboard

- Status: spec written. Not yet sent to the agent.
- Scope: typed API client, public branding endpoint, auth provider, theme and page shell, login page, dashboard, responsiveness and accessibility, one Playwright end-to-end test.
- Branch: spec-04-frontend-foundation.
- Out of scope: courses, attendance and profile pages, which come in Spec 05.
- Points to check when the agent's plan comes back: the access token never touches storage, the refresh token is in an HttpOnly cookie set by Next.js route handlers, every dashboard panel handles loading, empty, error and session expired states, and the null percentage shows a dash, not zero.

## 4. Template for the next review entry

Copy this block for each new spec.

### Spec NN: Title

- Status:
- Branch and pull request:
- What was reviewed: the plan, the code, or the final report.
- Result: approved, approved with changes, or rejected, with the reason.
- Decisions the agent made itself:
- Open issues and follow-ups:
- Commit hash:

### Spec 06: Class Timetable and Exam Datesheet

- Status: implementation complete on the feature branch.
- Branch and pull request: `spec-06-timetable-datesheet`; PR link to be added after push and CI.
- What was reviewed: implementation plan, migration, seed data, routes, repositories, frontend, isolation suite, and final evidence.
- Result: implementation pending final CI and merge confirmation.
- Evidence checked: SQLite constraint and backend suites; PostgreSQL CI service and source-of-truth constraint test are configured. Final response times, EXPLAIN, mutation proofs, Playwright and accessibility evidence are reported after execution.
- Decisions the agent made itself: timetable events belong to course offerings rather than individual dated enrollments; tenant-local wall-clock times use `TIME`; cancelled makeup classes remain visible.
- Open issues and follow-ups: push the branch, open/merge the PR only after CI passes, and confirm clean `main`/`origin/main`.
- Commit hash: to be added after final implementation commits.

### Spec 07A: Assignments and PDF Submissions

- Status: merged after GitHub CI passed.
- Branch and pull request: `spec-07a-assignments`, PR #5.
- What was reviewed: migration, tenant/student ownership, PDF validation and upload/delete routes, audit logging, seed data, generated API types, student UI, accessibility, and responsive layouts.
- Result: implemented the assignment API and student list/detail/upload/delete flows. Grading details and student-submission downloads remain out of scope.
- Decisions the agent made itself: statuses derive from the deadline and submission row; PDF bytes stay in the database so hard deletion is atomic; assignment deadlines are UTC instants; visibility follows active enrollments; the browser test deletes its final submission so it can be rerun against the same seeded database.
- Evidence checked: Ruff passed. Backend tests: 83 passed and 3 PostgreSQL-only tests skipped locally. Frontend lint, type check, and 26 unit tests passed. All 8 Playwright tests passed against a freshly seeded SQLite database with warmed frontend routes. Axe reported zero violations on all scanned pages.
- Open issues and follow-ups: GitHub CI passed the PostgreSQL constraints, assignment query plan, and migration round trip. Playwright allows additional assertion time for cold Next.js route compilation.
- Merge commit: `16aea0abcf182cea904a97576037e9051cf23ebf`.


### Spec 08: Visual Design System and Styling Polish

- Status: implemented on `spec-08-design-system`. GitHub CI and merge verification follow the feature-branch checks.
- Shared UI: tenant contrast tokens, remembered light and dark modes, original module icons, grouped desktop sidebar, mobile drawer, account dialog, and status feedback.
- Sign-in and dashboard: tenant logo fallback, password visibility, stable loading action, student header, module tiles, and summary panels.
- Courses, attendance, profile and assignments: shared tables and cards, detail breadcrumbs, attendance minimum markers, profile avatar, and status badges.
- Timetable and exams: tinted class blocks, makeup and cancelled labels, exam type and completed badges, and print styling. Attendance summary is also printable.
- Production builds exclude the local component gallery. Grades, fees, events, help desk, and library routes are absent.
- Local verification: frontend lint, TypeScript, production build, and 34 unit tests passed. The 12 browser journeys passed across the full run and the gallery rerun. All four tenant and color-scheme audits passed, producing 220 screenshots across 11 routes and five widths. Axe found zero violations in the passing scans.
- Production JavaScript: 722,294 bytes before and 753,741 after, uncompressed across all generated JavaScript assets. The fixed-size tenant logo uses a direct browser image to avoid shipping unused optimization code.
- Lighthouse on the local production build, two mobile trials: sign-in performance 89–99 before and 99 after. Dashboard performance 89–95 before and 83–85 after. Accessibility was 100 throughout. The slower dashboard showed more main-thread blocking, while measured layout shift fell from 0.055 to 0.024 in the first trial.
- Evidence: [before and after screenshots](spec-08-evidence/) and the `portal-browser-results` GitHub Actions artifact.

### Spec 09B: Grades and Results

- Status: implemented on `spec-09b-grades` using the approved discovery defaults. GitHub CI and merge verification are pending.
- Prerequisites: fetched `origin` and verified clean `main` matched `origin/main` at `bf9fb23` before branching. Spec 08 was merged in PR #6, superseding the pending merge status above.
- Handover discrepancy: Spec 07A stores submission PDFs in the database and serves assignment briefs to enrolled students. Student submission downloads were deferred. The graded status does not store earned marks, so assignment integration needs confirmation.
- Discovery Note: [Grades and Results](discovery/grades.md).
- Isolation proof: removing the base tenant filter failed the cross-tenant repository assertion. Removing the grades ownership filter failed the route suite with an extra enrollment. Both filters were restored.
- Local demo HTTP timings over five requests each on SQLite averaged 62.4 ms for grades, 28.0 ms for grade detail, and 48.7 ms for results. PostgreSQL EXPLAIN is configured in CI.

### Spec 09C: Fees and Accounts Ledger

- Part B merged through PR #7 at `b18cfa2` after backend, frontend, PostgreSQL, and Playwright CI passed.
- Branch: `spec-09c-fees`.
- Discovery Note: [Fees and Accounts Ledger](discovery/fees.md).
- Scope: read-only PKR ledger with exact minor units, date filters, pagination, and running balances computed from account entries.
- Local verification: eight targeted backend tests, frontend lint and type checking, and 35 frontend tests passed. The fees Playwright journey passed with zero axe violations.
- Isolation proof: the base tenant-filter mutation failed the cross-tenant repository test. The fee ownership mutation changed the balance and failed the ledger test. Both were restored.
- Query counts excluding authentication: one summary query and two ledger queries. Local SQLite demo requests averaged 16.6 ms and 34.7 ms respectively across five requests per endpoint. PostgreSQL EXPLAIN is configured in CI.

### Spec 09D: Events, Announcements and Notifications

- Part C merged through PR #8 at `6342975` after its PostgreSQL, frontend, and browser checks passed.
- Branch: `spec-09d-events`.
- Discovery Note: [Events and Notices](discovery/events.md).
- Isolation proof: the base tenant-filter mutation exposed a foreign event in the route test, and the notification ownership mutation caused an incorrect unread count. Both mutations were restored.
- Query counts excluding authentication: one each for the event list, detail, and announcements, and two for the inbox. Local SQLite read averages were 36.3 ms, 31.2 ms, 32.6 ms, and 106.5 ms respectively. PostgreSQL EXPLAIN is configured in CI.
- Local verification: seven targeted backend tests passed. The frontend regression suite and the new plain-text announcement test passed. The events, detail, and announcements axe scans reported zero violations after the notification button's visible and accessible labels were aligned.

### Spec 09E: Student Services

- Part D merged through PR #9 at `6aef1ab` after all CI checks passed.
- Branch: `spec-09e-services`.
- Discovery Note: [Student Services](discovery/services.md).
- Scope: Help Desk, Library Search, Office Contacts, and backend-enforced tenant module settings.
- Local verification: eight targeted backend tests, 36 frontend tests, and the Student Services browser journey passed. Axe reported zero violations on the ticket, Help Desk, Library Search, and Office Contacts pages.
- Isolation proof: the base tenant filter mutation failed the shared cross-tenant test. The ticket ownership mutation allowed another student to open a ticket and failed the ownership assertion. Both mutations were restored.
- Query counts excluding authentication: one each for the ticket list and contacts, two for ticket detail and library search. Local SQLite HTTP averages were 13.2 ms for the ticket list, 15.9 ms for library search, and 12.8 ms for contacts. PostgreSQL EXPLAIN is configured in CI.

### Spec 09F: Course Materials and Online Classes

- Part E merged through PR #10 at `d53b1a2` after all CI checks passed.
- Branch: `spec-09f-reference-modules`.
- Discovery Note: [Course Materials and Online Classes](discovery/course-materials.md).
- Scope: enrolled course access to syllabi, course contents, and external meetings. PLO, QEC and Read Quran remain deferred.
- Query counts excluding authentication: two per route, one to resolve active enrollment and one to read the offering resource. With concurrent browser and test workloads, the first timing run had outliers above 500 ms. The repeat without those processes averaged 40.3–51.5 ms across the four local SQLite endpoints, with a maximum of 97.9 ms. PostgreSQL EXPLAIN runs in CI.
- Both isolation mutations failed as expected and were restored. A second student can download the same file using their own active enrollment in its offering.
- Local verification: 25 targeted backend tests, 36 frontend tests, and the course resource browser journey passed. Axe found zero violations on the three resource pages. Protected PDF download passed in Playwright.

### Spec 09G: Calendar, Quick Links, and Theme Preferences

- Part F merged through PR #11 at `39889dc` after all CI checks passed.
- Branch: `spec-09g-student-features`.
- Discovery Note: [Calendar, Quick Links, and Theme](discovery/student-features.md).
- Scope: read-only academic calendar, dashboard quick links, and per-account light or dark mode. The profile stays read-only.
- Local verification: eight targeted backend tests and 36 frontend tests passed. Both browser journeys passed, with zero axe violations on the calendar, dark login, and dark dashboard.
- Isolation proof: the calendar tenant mutation included another tenant's event, and the preference ownership mutation changed another student's setting. Both assertions failed as expected. The final browser run started from restored code.
- Calendar and preference reads each perform one query beyond authentication. Local SQLite averages were 71.1 ms for calendar and 14.5 ms for preference reads. PostgreSQL EXPLAIN is configured in CI.

### Spec 09H: Student Portal Hardening and Release

- Part G merged through PR #12 at `218f4c9` after all CI checks passed.
- Branch: `spec-09h-hardening`.
- Discovery Note: [Student Portal Release](discovery/release.md).
- Local production browser test passed the nonce, session cookie, refresh, and axe checks.
- On the local SQLite demo API, four clients made 30 requests per route. p95 was 119.8 ms for dashboard, 83.2 ms for attendance, 130.9 ms for assignments, and 64.3 ms for grades.
- PostgreSQL backup restore, production browser smoke, dependency scans, full regression, and isolation mutation proofs are included in release CI.
- The local npm audit reported zero known vulnerabilities. The deployment notes record the process-local login limiter and provider-neutral release requirements.
- Production startup rejects placeholder or short signing secrets. Logs redact request identifiers other than the generated correlation ID. The demo seed now preserves other tenants and their records.

### Spec 10 Faculty Portal Foundation

- Branch `spec-10-faculty-foundation`. See the [discovery assumptions](discovery/faculty-foundation.md).
- Shared login, faculty profile, dashboard, current offerings, weekly timetable and minimal enrolled roster. The student portal retains its existing instructor name and routes. Attendance and all faculty writes are deferred.
- The tenant mutation returned a foreign offering from the repository. The instructor mutation returned HTTP 200 for another instructor's detail instead of 404. Both failed the isolation test. Both guards were restored and the suite passed.
- Local seeded PostgreSQL 16, one warm TestClient request per route including three authentication reads. Profile took 45.0 ms with 4 queries, dashboard 98.0 ms with 7, courses 57.1 ms with 4, detail 61.8 ms with 5 and roster 71.6 ms with 5. EXPLAIN showed bounded results and existing profile and class indexes. No additional performance index was justified on this dataset.
- The migration passes an empty upgrade, downgrade and re-upgrade and PostgreSQL constraint checks. The seed is repeatable. Backup verification includes both new tables.

- Local regression checks passed with 106 backend tests and 9 additional PostgreSQL tests, 42 frontend tests, lint and TypeScript. Three Playwright journeys passed using the CI login limit. Axe found zero violations across dashboard, courses, detail and roster at five widths in light and dark modes.

### Spec 11 Faculty Attendance Management

Branch `spec-11-faculty-attendance` builds on Spec 10, merged in PR #14 at `f8163ce`. See the [discovery note](discovery/faculty-attendance.md) and [implementation decisions](../DECISIONS.md#spec-11-faculty-attendance).

- Faculty can review their assigned regular and makeup classes by local date, mark a roster, correct eligible submissions and filter the course summary by risk. The dashboard lists open calls and correctable automatic absences. The existing student view reads the same records and uses the shared calculation.
- Migration 0012 adds meeting sessions, enrollment end dates, audit history and tenant deadlines. New marks are unique per meeting to support two classes on the same day. Unlinked history remains unique per date. The repeatable demo retains 1,100 marks per tenant, including 75 linked marks. The CI backup check covers sessions, records and attendance audits.
- The worker runs at startup and every 15 minutes, making a separate transaction per overdue class. Tests exercise holidays, cancelled classes, enrollment timing, different settings, replay, last-second teacher submission, corrections, locking and the exact boundary. No notifications or unlock features are included.
- Removing the tenant predicate made the repository accept another tenant's assignment. Removing the instructor predicate allowed a colleague's class to be read. Each mutation independently failed `test_attendance_isolation`. Restoring both guards passed the isolation suite. CI repeats both proofs.
- PostgreSQL EXPLAIN used the tenant and offering indexes, `uq_mark_session` for roster and correction lookups, `uq_roll_slot` for session lookup and `uq_legacy_mark` for unlinked dates. The existing indexes and integrity constraints cover these plans. No additional performance index was needed.

#### Local PostgreSQL 16 measurements

One TestClient request per operation in an isolated seeded schema, with a warm dashboard. SQL counts include authentication. The large class starts empty and then every mark is corrected. Measurements are elapsed times for individual samples, not latency guarantees.

| Operation | SQL executions | Elapsed ms |
| --- | ---: | ---: |
| Dashboard | 13 | 232.6 |
| Daily classes | 9 | 75.0 |
| Roster | 11 | 127.4 |
| First submission | 15 | 155.7 |
| Correction | 15 | 214.2 |
| Course summary | 7 | 104.4 |
| Worker, two tenants with no overdue classes | 13 | 96.5 |
| Roster of 150 | 11 | 127.7 |
| First submission of 150 | 15 | 278.8 |
| Correction of all 150 | 15 | 497.9 |
| Summary of 150 | 7 | 402.3 |
| Worker, simulated 25-hour catch-up with six automatic submissions and six locks | 67 | 940.6 |

All seeded endpoints and the normal scheduled scan finished under 500 ms in this run. The additional multi-class catch-up took longer. The worker rechecks ownership of the time slot, eligibility and deadline under a separate offering lock for each missed meeting. CI reports fresh timings and plans via `tests/test_attendance_performance.py`.

#### Verification

The backend checks cover cross-role denials, assistant access, stale submissions, audit actors and IPs, tenant-local dates, summary ordering and pagination. The PostgreSQL test confirms that reordered marks and optional remarks stay with their students. The migration round trip also preserves the earlier SQLite upload-limit triggers. Frontend lint, type checking, the production build and 45 component tests passed. Three local Chromium journeys passed, including unsaved navigation, keyboard entry, submission, correction, student visibility and foreign-class denial. Axe reported zero violations on the class list, filtered summary and the roster at 360, 640, 768, 1024, 1440 and 1920 px in light and dark modes. Each roster radio target measured at least 44 by 44 px.

### Spec 12 Faculty assignments and grading

Faculty manage drafts, brief downloads, assignment publication, closure, review, bulk grades, feedback and assessment results. Student visibility and confirmed absence rules are covered by the [discovery note](discovery/faculty-grading.md). Check [query measurements](grading-performance.md) and the grading journeys in backend/tests/test_faculty_grading.py and frontend/e2e/grading.spec.ts.

The isolation test first failed on the missing assignment route. Removing the grading repository tenant predicate and then its instructor assignment predicate each caused test_grading_isolation to fail. Both were restored and the eight checks in the proof runner passed. The migration upgrade, downgrade and second upgrade ran on an empty PostgreSQL 16 schema. Downgrade is meant for empty databases because the previous schema cannot represent null absences or fractional totals.
