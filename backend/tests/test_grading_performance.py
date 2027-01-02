"""Run only against the isolated PostgreSQL fixture, never the demo or live schema."""

from datetime import UTC, datetime, timedelta
from time import perf_counter

from sqlalchemy import event, select
from test_assignments import pdf_bytes
from test_auth import auth_client, login
from test_student_endpoints import headers
from test_timetable_postgres import postgres_session as postgres_session

from app.academics.models import Enrollment, Student
from app.assignments.models import Submission
from app.auth.models import User
from app.scripts.seed import seed_demo_data, stable_id


def test_grading_query_plans(postgres_session):
    db = postgres_session
    connection = db.get_bind()
    seed_demo_data(connection, "throwaway-password")
    client = auth_client(db)
    auth = headers(login(client, username="faculty01").json()["access_token"])
    calls = []

    def record(conn, cursor, statement, parameters, ctx, many):
        calls.append((statement, parameters, many))

    seen_plans = set()

    def measure(label, callback, limit):
        calls.clear()
        event.listen(connection, "before_cursor_execute", record)
        try:
            start = perf_counter()
            response = callback()
            elapsed = (perf_counter() - start) * 1000
        finally:
            event.remove(connection, "before_cursor_execute", record)
        print(f"{label}: {len(calls)} SQL executions in {elapsed:.1f} ms")
        assert len(calls) <= limit, (label, len(calls))
        # EXPLAIN without ANALYZE never replays a write. Log plan nodes only.
        for sql, params, many in calls:
            sql = sql.strip()
            if sql.startswith(("SELECT", "INSERT", "UPDATE")) and any(
                table in sql
                for table in ("submissions", "enrollments", "assessment_results", "assignments")
            ):
                if (label, sql) in seen_plans:
                    continue
                seen_plans.add((label, sql))
                plan = connection.exec_driver_sql(
                    "EXPLAIN " + sql, params[0] if many and isinstance(params, list) else params
                ).all()
                for (line,) in plan:
                    node = line.split("  (cost")[0].strip()
                    if "  (cost" in line and ("Scan" in node or line == plan[0][0]):
                        print(label, sql.split()[0], node)
        assert response.is_success, (label, response.status_code, response.text[:100])
        if "pdf" in response.headers.get("content-type", ""):
            return response.content
        return response.json()

    base = "/api/v1/faculty/"

    def get(path):
        return client.get(base + path, headers=auth)

    assert get("dashboard").status_code == 200  # Warm up authentication and SQL compilation.

    def call(method, path, data=None, files=None):
        return measure(
            method
            + " "
            + "/".join("{id}" if len(part) == 36 else part for part in path.split("/")),
            lambda: client.request(method, base + path, headers=auth, json=data, files=files),
            30,
        )

    now = datetime.now(UTC)
    course = "courses/" + str(stable_id("demo-a", "offering", "FIC101"))
    draft = dict(
        title="Exercise",
        assignment_type="quiz",
        total_marks=10,
        starts_at=(now - timedelta(days=2)).isoformat(),
        deadline_at=(now - timedelta(days=1)).isoformat(),
    )
    path = "assignments/" + call("POST", course + "/assignments", draft)["id"]
    call("GET", "assignments")
    call("GET", path)
    call("PATCH", path, {"title": "Exercise 1"})
    pdf = pdf_bytes()
    call("PUT", path + "/brief", files={"file": ("brief.pdf", pdf)})
    call("GET", path + "/brief")
    call("DELETE", path + "/brief")
    call("DELETE", path)
    path = "assignments/" + call("POST", course + "/assignments", draft)["id"]
    call("POST", path + "/publish")
    exam_data = dict(name="Exercise", category="Quiz", total_marks=10, weight=20)
    exams = "courses/" + str(stable_id("demo-a", "offering", "FIC202")) + "/assessments"
    call("DELETE", "assessments/" + call("POST", exams, exam_data)["id"])
    call("GET", course + "/assessments")
    exam = "assessments/" + next(
        e["id"] for e in get(course + "/assessments").json()["items"] if not e["published"]
    )
    tid = stable_id("demo-a", "tenant", "demo-a")
    oid = stable_id("demo-a", "offering", "FIC101")
    template = db.scalar(select(Student).where(Student.tenant_id == tid))
    for index in range(140):
        uid = stable_id("demo-a", "extra_user", str(index))
        sid = stable_id("demo-a", "extra_student", str(index))
        db.add(
            User(
                id=uid,
                tenant_id=tid,
                username=f"disabled-{index}",
                password_hash="disabled",
                is_active=False,
            )
        )
        db.flush()
        db.add(
            Student(
                id=sid,
                tenant_id=tid,
                user_id=uid,
                registration_number=f"EX-{index:04d}",
                full_name=f"Fictional student {index}",
                email=f"extra-{index}@example.invalid",
                program_id=template.program_id,
                current_term_id=template.current_term_id,
            )
        )
        db.flush()
        db.add(
            Enrollment(
                tenant_id=tid,
                student_id=sid,
                course_offering_id=oid,
                enrolled_at=datetime.now(UTC) - timedelta(days=1),
            )
        )
    db.commit()

    from uuid import UUID

    for e in db.scalars(select(Enrollment).where(Enrollment.course_offering_id == oid)):
        db.add(
            Submission(
                tenant_id=tid,
                assignment_id=UUID(path.split("/")[1]),
                enrollment_id=e.id,
                course_offering_id=oid,
                file_name="sample.pdf",
                file_size=len(pdf),
                file_content=pdf,
            )
        )
    db.commit()
    rows = call("GET", path + "/submissions")["items"]
    assert len(rows) == 150
    sub = path + "/submissions/" + rows[0]["submission_id"]
    call("GET", sub + "/file")
    call("PUT", sub + "/grade", {"marks": 8})
    call(
        "PUT",
        path + "/grades",
        {"rows": [dict(submission_id=r["submission_id"], marks=9) for r in rows]},
    )
    assert all(r["marks"] == "9.00" for r in get(path + "/submissions").json()["items"])
    call("POST", path + "/grades/publish")
    call("POST", path + "/grades/unpublish")
    call("POST", path + "/close")
    rows = call("GET", exam + "/marks")["items"]
    assert len(rows) == 150
    call(
        "PUT",
        exam + "/marks",
        {"rows": [dict(enrollment_id=r["enrollment_id"], marks=9) for r in rows]},
    )
    assert all(r["marks"] == "9.00" for r in get(exam + "/marks").json()["items"])
    call("GET", exam + "/preview")
    call("POST", exam + "/publish")
    call("POST", exam + "/unpublish")


def test_grading_checks(postgres_session):
    import pytest
    from sqlalchemy.exc import IntegrityError

    from app.assignments.models import Assignment
    from app.grades.models import AssessmentResult

    db = postgres_session
    seed_demo_data(db.get_bind(), "throwaway-password")
    sub = db.scalar(select(Submission).where(Submission.marks_obtained.is_not(None)))
    work = db.get(Assignment, sub.assignment_id)
    result = db.scalar(select(AssessmentResult))
    for obj, key, bad in [
        (work, "status", "invalid"),
        (work, "total_marks", 1),
        (sub, "marks_obtained", -1),
        (sub, "marks_obtained", 1000),
        (result, "marks_obtained", -1),
        (result, "absent", True),
        (result, "marks_obtained", None),
    ]:
        with pytest.raises(IntegrityError), db.begin_nested():
            setattr(obj, key, bad)
            db.flush()
