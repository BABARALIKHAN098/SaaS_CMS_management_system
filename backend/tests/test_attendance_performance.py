"""Run only against the isolated PostgreSQL fixture, never the demo or live schema."""

from datetime import UTC, datetime, timedelta
from time import perf_counter

from sqlalchemy import event, select
from test_auth import auth_client, login
from test_student_endpoints import headers
from test_timetable_postgres import postgres_session as postgres_session

from app.academics.models import Enrollment, Student
from app.attendance.worker import run_once
from app.auth.models import User
from app.scripts.seed import seed_demo_data, stable_id


def test_roll_call_query_plans(postgres_session):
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
            if sql.startswith(("SELECT", "INSERT", "UPDATE")) and any(
                table in sql
                for table in ("attendance_", "enrollments", "class_sessions", "makeup_classes")
            ):
                if sql in seen_plans:
                    continue
                seen_plans.add(sql)
                plan = connection.exec_driver_sql(
                    "EXPLAIN " + sql, params[0] if many and isinstance(params, list) else params
                ).all()
                for (line,) in plan:
                    node = line.split("  (cost")[0].strip()
                    if "  (cost" in line and ("Scan" in node or line == plan[0][0]):
                        print(label, sql.split()[0], node)
        if isinstance(response, dict):
            assert response["failed"] == 0
            return response
        assert response.status_code == 200, response.status_code
        return response.json()

    base = "/api/v1/faculty/"

    def get(path):
        return client.get(base + path, headers=auth)

    assert get("dashboard").status_code == 200  # Warm up authentication and SQL compilation.
    measure("dashboard", lambda: get("dashboard"), 15)
    classes = measure("classes", lambda: get("attendance/classes"), 10)
    slot = next(m for m in classes["items"] if m["start_time"] == "00:00:00")
    path = "attendance/sessions/" + slot["session_key"]
    roster = measure("roster", lambda: get(path), 12)

    def submit(data, status):
        return client.put(
            base + path,
            headers=auth,
            json={
                "version": data["version"],
                "records": [
                    {"enrollment_id": r["enrollment_id"], "status": status}
                    for r in data["students"]
                ],
            },
        )

    saved = measure("submit", lambda: submit(roster, "present"), 16)
    measure("edit", lambda: submit(saved, "late"), 16)
    summary = "courses/" + slot["offering_id"] + "/attendance/summary"
    measure("summary", lambda: get(summary), 8)
    measure("worker", lambda: run_once(db), 16)
    # Verify each array position stays associated with the right student.
    first, second, *rest = saved["students"]
    version = get(path).json()["version"]
    mixed = [dict(enrollment_id=r["enrollment_id"], status="late") for r in rest]
    mixed += [
        dict(enrollment_id=second["enrollment_id"], status="leave", remark="Approved"),
        dict(enrollment_id=first["enrollment_id"], status="absent"),
    ]
    response = client.put(base + path, headers=auth, json={"version": version, "records": mixed})
    assert response.status_code == 200
    check = get(path).json()["students"]
    assert [(s["status"], s["remark"]) for s in check[:2]] == [
        ("absent", None),
        ("leave", "Approved"),
    ]

    # Use a fresh meeting for the larger first submission and the subsequent full edit.
    auth = headers(login(client, tenant_slug="demo-b", username="faculty01").json()["access_token"])
    slots = get("attendance/classes").json()["items"]
    slot = next(m for m in slots if m["start_time"] == "00:00:00")
    path = "attendance/sessions/" + slot["session_key"]
    summary = "courses/" + slot["offering_id"] + "/attendance/summary"
    tid = stable_id("demo-b", "tenant", "demo-b")
    oid = stable_id("demo-b", "offering", "FIC101")
    template = db.scalar(select(Student).where(Student.tenant_id == tid))
    for index in range(140):
        uid = stable_id("demo-b", "extra_user", str(index))
        sid = stable_id("demo-b", "extra_student", str(index))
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
    large = measure("roster150", lambda: get(path), 12)
    assert len(large["students"]) == 150 and large["version"] == 0
    saved = measure("save150", lambda: submit(large, "present"), 17)
    measure("edit150", lambda: submit(saved, "absent"), 16)
    check = get(path).json()["students"]
    assert len(check) == 150 and all(r["status"] == "absent" for r in check)
    measure("summary150", lambda: get(summary), 8)
    now = datetime.now(UTC) + timedelta(days=1, hours=1)
    result = measure("catchup", lambda: run_once(db, lambda: now), 250)
    print(f"catchup result: {result}")
    assert result["automatic"] >= 1
