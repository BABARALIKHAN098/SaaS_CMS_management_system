# Decisions

## 2026-12-05

- Used SQL `CHECK` constraints for all status and role fields instead of PostgreSQL enum types, so status changes do not require enum-type migrations.
- Applied composite `(tenant_id, id)` foreign keys to tenant-owned references, and added matching unique constraints to referenced tables to prevent cross-tenant links.
- Chose the student status values `active`, `inactive`, `graduated`, and `suspended`; the specification requires a constrained status but does not enumerate its values.
- Used ISO-like fictional `FIC` course and program codes, `.invalid` email addresses, null phone numbers, and fictional instructor/student labels to keep all seed data non-real.
- Seeded eight current-term course offerings, with each student enrolled in five or six; two students per tenant have 13 of 20 attendances in the first course (below 75%).
- Used UUIDv5 for stable demo record IDs. Argon2 password hashes are salted and therefore intentionally differ when the seed is rerun, while the logical records and row counts remain stable.
- Used SQLite for fast isolated schema and repository tests; the CI workflow separately exercises the migration against PostgreSQL 16.
- Applied `alembic upgrade head` before starting the backend in Compose so a fresh `docker compose up` initializes the schema automatically.
- Chose `#2563EB` and `#16A34A` as the fictional blue and green tenant theme colors.

## 2026-12-05 - Authentication and tenant security

- Used PyJWT with HS256 access tokens. Production startup rejects the committed placeholder signing key.
- Access tokens expire after 15 minutes; refresh tokens expire after 7 days and are stored only by SHA-256 hash.
- Used in-process memory for login rate limiting. It is sufficient for a single-process Slice 1 deployment but should be replaced by shared storage before horizontal scaling.
- Account lockout lasts 15 minutes after 10 consecutive password failures.
- Unknown tenants cannot have an audit-log row because tenant_id is mandatory and tenant-owned foreign keys are enforced. Known-tenant login failures are audited with user_id null when the username is unknown.
- Unknown usernames use a precomputed Argon2 dummy hash to keep password verification work similar to known-user verification.
- Refresh-token reuse revokes every active refresh token for the user.
- Kept the cross-tenant route suite as a shared `PROTECTED_ROUTES` tuple; future route tests can be added there with one entry.

## 2026-12-05 - Student data endpoints

- The attendance `total_classes` field is the countable-class denominator (`present + late + absent`); `leave` remains separately reported and is excluded from that total and the percentage.
- Applied the shared page/page_size pagination convention to enrollment and attendance summary collections as well as attendance-record details.
- Calculated dashboard totals with a student profile query and one grouped attendance query after current-context validation; course count does not add per-course queries.

## 2026-12-05 - Frontend foundation

- The tenant slug is resolved from `<tenant>.localhost`; `NEXT_PUBLIC_TENANT_SLUG` is the local-development fallback.
- The refresh token is handled only by Next.js auth route handlers and stored in an HttpOnly, Secure in production, SameSite=Lax cookie. The access token exists only in frontend memory.
- The backend public branding endpoint supplies unauthenticated theme data; the protected theme endpoint supplies theme data after sign-in.

## 2026-12-05 - Student pages

- Kept `/api/v1/me/theme` limited to branding fields. `/api/v1/me` returns the tenant timezone and `/api/v1/me/attendance` returns the tenant's configured minimum percentage, so neither value is hard-coded in the UI.
- Did not add a term selector; the enrollments endpoint already defaults to the current term. The courses list defaults to enrolled status.
- Return-after-login accepts only same-site relative paths and falls back to `/dashboard` for absolute, protocol-relative, or malformed targets.
- Protected page requests wait until session restoration completes, so an unauthenticated first render cannot trigger a premature session-expired redirect and lose the requested return path.
- Kept unavailable syllabus and course-content sections as explicitly labelled, non-interactive placeholders. Profile is read-only and missing displayed values use a dash.
- Attendance dates are date-only in the API, so formatting preserves the recorded calendar day while using the tenant timezone for readable display.
- Pagination's unavailable previous/next actions remain keyboard-focusable with `aria-disabled` and visible focus indicators, so keyboard users can inspect all pagination controls without activating an invalid page.
- Added the demo tenant subdomains to the configured CORS allowlist because the browser calls the API directly from each tenant-specific origin.
- Raised the login-attempt limit only in the E2E CI job, so independent journey tests do not trip the production-default limit while backend rate-limit behavior remains covered by backend tests.

## 2026-12-05 - Timetable and datesheet

- Stored class_sessions, makeup_classes, and exams against course offerings, with composite `(tenant_id, course_offering_id)` foreign keys.
- Made class sessions a repeating Monday-to-Sunday pattern; weekday 0 is Monday. Makeup classes apply on a specific date.
- Makeup status uses `scheduled`, `held`, or `cancelled`; cancelled makeups remain in day responses. Exam type uses `mid_term` or `final_term`.
- The day endpoint defaults to the tenant-timezone date using `datetime.now(UTC).astimezone(ZoneInfo(...))`, not `datetime.utcnow()`.
- The timetable and datesheet repositories include only enrolled courses in the tenant's current term.
- Automatic absence after missed faculty attendance remains a future Faculty Portal requirement.

## 2026-12-05 - Assignments and PDF submissions

- Assignment visibility is based on the signed-in student's enrolled offerings, without accepting tenant or student IDs from request input. Foreign tenant and non-enrolled student assignment IDs use the same 404 behavior.
- Assignment state is computed at read time: a stored graded/submitted submission wins; otherwise the state is `expired` at or after the deadline and `pending` before it. No `overdue` status is used.
- Assignment start and deadline timestamps are UTC-aware instants. Submission is not open before `starts_at`; equality with `deadline_at` is closed.
- Kept PDF bytes in the submissions and brief fields so hard deletion removes a submission file and row in the same transaction. Submission rows store file metadata only, not submitted text. Brief files are served only through an enrolled-student endpoint with attachment disposition and `X-Content-Type-Options: nosniff`.
- Used `filetype` for byte-content type detection and `pypdf` strict parsing plus catalog/action traversal to reject encrypted, malformed, JavaScript, launch-action, and embedded-file PDFs. The client MIME type and extension are not trusted.
- The backend clock is injected through a callable `Clock` dependency, which allows exact boundary tests without wall-clock sleeps.
- Use hard deletes for replaceable submissions: deleting removes the submission row and PDF bytes, then a new upload creates a fresh row. The unique `(tenant_id, assignment_id, enrollment_id)` constraint therefore remains effective. Upload and delete audit rows are retained separately.
- Store one submission per tenant/assignment/enrollment. Both assignment and enrollment references include tenant and course offering keys so a submission cannot cross tenants or courses.
- Keep grading display and submitted-file download out of this implementation until confirmed; the schema reserves only the submitted/graded workflow state needed to prevent deletion of graded work.
- Seed four stable fictional assignments per demo tenant to demonstrate pending, submitted, graded, and expired states, with one available brief and deterministic PDF submissions. Assignment list filtering and pagination use fixed count/list queries and are restricted to enrolled offerings in the current term.
- SQLite migration tests enforce the upload-limit range with insert/update triggers because SQLite cannot add the needed `CHECK` constraint in place without rebuilding the referenced tenant table. PostgreSQL uses a named database `CHECK` constraint, covered by the PostgreSQL-specific test.


## Spec 08 design foundations

- Use the operating system's UI font and installed fallback fonts for Urdu and Hindi. The portal ships no font files and makes no external font requests.
- Respect the operating system color scheme on first visit. An explicit choice is stored in the browser and applied before hydration.
- Keep the original tenant color for branded fills. Choose the higher-contrast foreground from black and white and move the hover fill away from that foreground.
- Use the native modal dialog for mobile navigation so the browser manages the modal focus scope and Escape dismissal.

- Portal navigation lists existing destinations and uses a grouped sidebar on desktop and modal drawer on narrower screens. Future modules retain their existing placeholders.
- The module icons and empty-state illustration are original repository assets with no external asset dependency. Tenant logo and sign-in images are supplied by the tenant.
- The development gallery uses a development-only Next.js page extension so the route and gallery bundle are absent from the production build.

## Spec 09B grades and results

- Seed an institution-specific grade scale for each demo tenant. Published results snapshot the applied letter grade, grade points and failed flag so historical results survive later scale changes.
- Term results use non-current terms whose end date has passed in the tenant timezone. The result stores the semester number because the mapping is specific to each student's enrollment.
- Classmate comparison uses the most recent completed term in the student's enrollment history and the same tenant and program. Only students with published, credit-bearing results count toward the configured minimum. Counts use credit-weighted totals before display rounding.
- Seed assessment marks independently of assignment submissions. The portal scope defers transcripts and submission downloads.

## Spec 09C accounts ledger

- Store PKR amounts as integer minor units. A debit increases the balance owed and a credit decreases it. An opening balance can be posted as an account entry.
- Send minor units as decimal strings in API responses to preserve their exact value in JavaScript.
- Compute each balance over the student's full ledger by date and entry ID. Apply filters and pagination after computing the running balances.

## Spec 09D campus events and notices

- Published upcoming results include ongoing events until the event end time. Event timestamps are serialized in UTC and displayed in the tenant timezone.
- An announcement can target the entire tenant, a program, or an actively enrolled course offering. Announcements and notifications render as plain text.
- Notifications are portal-only. Marking a notification read preserves the original read time on repeated requests. The student sees only their own notifications and unread count.

## Spec 09E student services

- Ticket creation is limited to five tickets in a rolling hour for a student. PostgreSQL row locking serializes creation and protects replies from a concurrent status change.
- Library Search is enabled per tenant through the module settings. Searches use case-insensitive literal prefixes for title, author, and ISBN. Results stay within the verified student's tenant.
- Staff replies and office contacts use fictional demo data.

## Spec 09F course materials and online classes

- Access follows active enrollment in the specific tenant offering. A syllabus and session list belong to the offering, while materials also support folders.
- Course PDFs use the same private attachment response as assignment briefs. Resource metadata queries omit PDF bytes, and demo PDFs pass the assignment validator before seeding.
- Only HTTPS resource and meeting URLs are emitted. External links suppress the referrer.

## Spec 09G calendar, quick links, and theme

- Academic calendar entries use date-only values. Filtering includes any entry whose date span intersects the selected range.
- Quick links go to fixed student portal pages.
- The first version saves light or dark mode under the authenticated student record. A null account preference preserves the existing device and operating system behavior.

## Spec 09H release hardening

- Production frontend scripts use a fresh nonce per rendered response. The API origin is configured at build time. Keep rendered HTML out of shared caches.
- Application request logs use route templates and omit user IDs, raw paths, query strings, tokens, and request bodies. The production Uvicorn command disables raw access logs.
- PostgreSQL backups include stored PDFs. CI restores both fictional tenants into a separate database and compares row counts and PDF checksums.
- The demo seed operation is scoped to reserved demo tenant slugs. Faculty-side automatic absence when a teacher does not take attendance remains a future Faculty Portal requirement.

## Sign-in campus backdrop

- Generated the fictional campus photograph with the built-in ImageGen tool and encoded it as `frontend/public/campus-sign-in.webp`. The default backdrop is shared across tenants. A tenant's configured sign-in image takes precedence.

## Spec 10 faculty foundation

The assignment table controls authorization. Keep instructor_name synchronized with the primary instructor during seeding for student compatibility until it can be derived. Use the assumptions in docs/discovery/faculty-foundation.md. Faculty phone is optional. Downgrade requires removing faculty accounts first to restore the student-only check.

- Each tenant has eight current offerings. Three instructors have three assignments each, including a shared section. One additional assignment covers the past term. Unassigned and unowned term filters return empty lists.
- The verified user and tenant determine the current faculty profile on every request. Login and refresh return role metadata so the browser can restore the right portal. Faculty reuse public tenant branding and device-local appearance preferences. Student notices, modules and account preference requests remain student-only.
- Faculty course detail uses Overview and Students controls. The roster defaults to 20 rows, accepts up to 100 and caps page numbers at one million. Historical term filtering is available through the API.
- SQLite test databases are discarded after use. A separate test runs upgrade, downgrade and upgrade on an empty schema before inserting constraint fixtures. The PostgreSQL run uses a temporary schema in a rolled-back transaction.
- The development content security policy accepts the configured API origin to support isolated local testing. Production policy is unchanged.

- The branch dependency audit flagged pypdf 6.21.4 (CVE-2026-150312). Raise the floor to the audit's fix version 7.2.0 and allow compatible 7.x releases. Check PDF handling and demo generation with 7.4.2.

- The release browser suite exposed shared screen regressions. Keep the campus photograph and apply the active color scheme to the login panel, provide 44 px mobile top-bar targets, and draw resource arrows with borders to preserve exact accessible link names.

## Spec 11 Faculty Attendance

- Use [the attendance discovery note](docs/discovery/faculty-attendance.md). The existing demo timetable includes two Friday meetings of the same offering. The accepted plan replaces daily uniqueness for new marks with per-enrollment session uniqueness. Historical marks without a reliable session keep their original dates, results and a partial daily unique index. No invented actors. Downgrade is for empty databases because the older schema cannot represent two meetings in one day.
- Composite foreign keys bind each new mark to its enrollment, offering, date and session. Generated source columns enforce a tenant-specific timetable reference for each kind. A dedicated attendance audit log holds IDs, state changes, action, timestamp and request IP only. System actions have no user or IP.
- Attendance activation defaults to migration or tenant creation time. Record a known enrollment end as ended_at. An inactive enrollment with no trustworthy end is ineligible for reconstructed attendance.

- Opaque keys encode offering, date and local start. The server resolves the timetable and authorization independently on each request. A timetable collision at the same start is blocked. The roster includes enrollment IDs, remarks and version for editing. PUT expects the current version (zero on first save). Lock the offering before reading the session and write changes and audit rows in one transaction. Same-value saves are no-ops.
- Aggregate counts in SQL and apply the exact student calculation before sorting, filtering and slicing each course. Undefined percentages sort last. The average and risk count always refer to the whole course. The dashboard includes open calls and correctable automatic absences across the combined grace and correction periods.

- A separate Compose worker runs immediately and every 15 minutes. It scans active tenants from activation and rechecks the source and deadline under the same offering lock as a faculty save. Each overdue meeting commits independently. Server checks enforce the deadline between sweeps, including when a job is delayed. Automatic corrections keep the original edit cutoff. No notifications are sent. Student and parent notifications remain a possible future feature.

- Demo tenants use UTC and receive midnight practice meetings for the first two instructors every time the seed runs. Attach 75 of the 1,100 marks to verified regular and makeup examples, leave other legacy rows unchanged and use two all-absent historical rosters to demonstrate manual and automatic submissions without changing students' percentages.

- PostgreSQL writes each class as a batch using typed arrays for the per-student fields. Insert and update queries share the actor, session and marking time. The SQLite test path uses parameter batches. Lock existing roll rows when checking a faculty edit so a concurrent expiry cannot be reverted. The migration reinstates the SQLite upload limit triggers when rebuilding the tenant table.
- Use the existing protected faculty pages and native radio buttons with a visible focus outline, mobile cards through 640 px and a countdown based on the server's remaining seconds. Course summaries use the shareable `?tab=attendance` URL. On a version conflict the user can reload the roster. Drafts stay in memory and navigation prompts before discarding changes.
- Query tests use a temporary PostgreSQL schema and instrument SQL executions including authentication. The test checks query budgets, prints timings and reports EXPLAIN plan nodes without bind values. Wall time varies with machine load. Verify the 500 ms goal against the seeded endpoints and scheduled sweep separately from catch-up runs that commit each missed meeting.

## Spec 12 Faculty grading

- Preserve historical assignment visibility on upgrade. Legacy rows without a known author or numeric marks retain nulls. Faculty creation always specifies draft and the verified profile. Keep the existing student description field for instructions. Assignment totals use NUMERIC(9,2). Return whole student totals as integers for compatibility and fractional values as decimal strings.
- Reuse the assignment PDF validator, attachment response and database storage. Brief changes are draft-only. Manual closure after the deadline preserves student history. Deadline extension after grading is locked so previously reviewed submissions cannot reopen.
- Lock the assigned offering before mutations, check supplied versions after locking and validate the full roster batch before writing. PostgreSQL uses typed arrays for bulk saves, with per-row audit entries committed in the same transaction. SQLite uses ORM writes. No feedback, file names or file content in the audit log.
- Link at most one assignment to one same-offering assessment with the same maximum. sync_assignment owns transfer of marks. Linked results only accept direct absences for non-submitters after the deadline. Either publication control coordinates both sides. Assessment completeness takes precedence over partial publication.
- The earlier calculate_gpa computes credit-weighted GPA. Keep it unchanged. calculate_course is shared by preview and publication. Sum the weighted decimal fractions, round once half up to two places and select the highest qualifying tenant scale threshold. An explicit absence adds zero while retaining its weight. A missing result prevents calculation. A course result requires a complete set of published assessments totaling 100%. Preserve an existing semester number. For a new result, reuse the same student's recorded semester for that term or increment the most recent prior term's semester. Use 1 when no prior result exists. This is an assumption because enrollments lack a semester ordinal.
- Keep the project-provided attendance navigation guard shared with grading. Draft edits live only in browser memory. A failed upload after saving a draft leaves that draft available for retry.
