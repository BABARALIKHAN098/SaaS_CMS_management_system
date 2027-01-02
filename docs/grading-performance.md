# Faculty grading performance

PostgreSQL 16, local Docker, FastAPI TestClient including authentication. This sample used seed data and expanded FIC101 to 150 active students before the roster and grading requests. Individual measurements vary with host load. The first bulk saves took 589.4 and 624.5 ms. The following run used typed PostgreSQL arrays and checked all 150 marks after each write.

| Operation | SQL executions | Elapsed ms |
|---|---:|---:|
| Create draft | 7 | 53.8 |
| List assignments | 6 | 59.0 |
| Read assignment | 5 | 36.8 |
| Edit assignment | 9 | 51.4 |
| Upload brief | 11 | 190.7 |
| Download brief | 5 | 31.4 |
| Remove brief | 10 | 45.1 |
| Delete draft | 10 | 48.8 |
| Create second draft | 7 | 43.4 |
| Publish assignment | 10 | 88.0 |
| Create assessment | 8 | 89.8 |
| Delete assessment | 11 | 62.1 |
| List assessments | 7 | 67.2 |
| Submission roster | 7 | 179.8 |
| Download submission | 7 | 88.4 |
| Grade one | 11 | 103.5 |
| Grade 150 | 11 | 229.4 |
| Publish grades | 11 | 229.1 |
| Unpublish grades | 11 | 211.0 |
| Close assignment | 10 | 50.0 |
| Marks grid | 8 | 70.9 |
| Save 150 marks | 12 | 236.9 |
| Preview results | 10 | 240.1 |
| Publish results | 19 | 248.9 |
| Unpublish results | 19 | 293.9 |

Run `python -m pytest -s tests/test_grading_performance.py` from backend with TIMETABLE_POSTGRES_TEST_URL pointing to a test instance. Each test creates a temporary schema. The instrumented test runs EXPLAIN without ANALYZE so writes are never replayed. The roster used the tenant registration and enrollment indexes. Assignment and mark lookups could use the existing tenant keys and primary keys. The small seed did not justify a new index. The query budget includes authorization and audit writes.
