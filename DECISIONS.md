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
