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
