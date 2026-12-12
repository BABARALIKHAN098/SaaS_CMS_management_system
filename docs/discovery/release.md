# Part H Discovery Note — Student Portal Release

## Confirmed

- This part verifies the approved Student Portal scope on a clean checkout.
- Verify tenant and student isolation, production settings, dependency scans, protected PDF access, backup and restore, and seeded endpoint performance.
- Deployment instructions stay provider-neutral.

## Approved implementation defaults

- Production frontends run a Next.js build behind TLS and use a distinct configured API origin.
- The recovery rehearsal restores the fictional PostgreSQL dataset into a new database and compares records and PDF checksums.
- The load check uses four concurrent requests and reports p95 latency for dashboard, attendance, assignments, and grades.
