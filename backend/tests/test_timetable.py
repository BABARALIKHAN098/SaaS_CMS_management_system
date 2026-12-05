import inspect
from datetime import date, time, timedelta

import pytest
from sqlalchemy import event
from test_student_endpoints import build_student_portal, headers

from app.academics.models import Enrollment
from app.timetable.models import ClassSession, Exam, MakeupClass
from app.timetable.repository import TimetableRepository


def test_timetable_repository_contains_tenant_and_enrollment_guards():
    weekly_source = inspect.getsource(TimetableRepository.weekly_sessions)
    assert "ClassSession.tenant_id == self.tenant_id" in weekly_source
    assert "Enrollment.student_id == student_id" in weekly_source


@pytest.fixture
def student_portal(db_session):
    return build_student_portal(db_session)


def add_calendar_data(portal):
    db = portal["db_session"]
    today = date.today()
    tenant_a = portal["tenant_a"]
    tenant_b = portal["tenant_b"]
    offering_a = portal["offerings"][("A", 1)]
    offering_a2 = portal["offerings"][("A", 2)]
    offering_a_unique_to_a2 = portal["offerings"][("A", 1, "B")]
    offering_b = portal["offerings"][("B", 1)]
    db.add(
        Enrollment(
            tenant_id=tenant_a.id,
            student_id=portal["student_a2"].id,
            course_offering_id=offering_a_unique_to_a2.id,
            status="enrolled",
            enrolled_at=portal["enrollments"]["a2-owned"].enrolled_at,
        )
    )
    db.flush()
    db.add_all(
        [
            ClassSession(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a.id,
                weekday=today.weekday(),
                start_time=time(9),
                end_time=time(10),
                room="A-Room",
            ),
            ClassSession(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a2.id,
                weekday=today.weekday(),
                start_time=time(11),
                end_time=time(12),
                room="A2-Room",
            ),
            ClassSession(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a_unique_to_a2.id,
                weekday=today.weekday(),
                start_time=time(17),
                end_time=time(18),
                room="A2-ONLY-Room",
            ),
            ClassSession(
                tenant_id=tenant_b.id,
                course_offering_id=offering_b.id,
                weekday=today.weekday(),
                start_time=time(9),
                end_time=time(10),
                room="B-Room",
            ),
            MakeupClass(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a.id,
                class_date=today,
                start_time=time(13),
                end_time=time(14),
                room="A-Makeup",
                reason="Reschedule",
                status="scheduled",
            ),
            MakeupClass(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a.id,
                class_date=today + timedelta(days=1),
                start_time=time(15),
                end_time=time(16),
                room="A-Cancelled",
                reason="Cancelled",
                status="cancelled",
            ),
            MakeupClass(
                tenant_id=tenant_b.id,
                course_offering_id=offering_b.id,
                class_date=today,
                start_time=time(13),
                end_time=time(14),
                room="B-Makeup",
                reason="Other",
                status="scheduled",
            ),
            Exam(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a.id,
                exam_type="mid_term",
                exam_date=date(2026, 5, 1),
                start_time=time(9),
                end_time=time(11),
                room="A-Hall",
            ),
            Exam(
                tenant_id=tenant_a.id,
                course_offering_id=offering_a.id,
                exam_type="final_term",
                exam_date=date(2026, 6, 1),
                start_time=time(13),
                end_time=time(15),
                room="A-Hall",
            ),
            Exam(
                tenant_id=tenant_b.id,
                course_offering_id=offering_b.id,
                exam_type="mid_term",
                exam_date=date(2026, 5, 1),
                start_time=time(9),
                end_time=time(11),
                room="B-Hall",
            ),
        ]
    )
    db.commit()


def test_week_day_makeup_and_exam_isolation(student_portal):
    add_calendar_data(student_portal)
    client = student_portal["client"]
    week = client.get("/api/v1/me/timetable/week", headers=headers(student_portal["token_a"]))
    assert week.status_code == 200
    assert week.json()["timezone"] == "UTC"
    assert {item["room"] for item in week.json()["items"]} == {"A-Room", "A2-Room"}
    assert "A2-ONLY-Room" not in str(week.json())

    day = client.get(
        f"/api/v1/me/timetable/day?date={date.today().isoformat()}",
        headers=headers(student_portal["token_a"]),
    )
    assert day.status_code == 200
    assert {item["type"] for item in day.json()["items"]} == {"regular", "makeup"}
    assert "B-Room" not in str(day.json())
    assert "B-Makeup" not in str(day.json())

    makeup = client.get("/api/v1/me/timetable/makeup", headers=headers(student_portal["token_a"]))
    assert makeup.status_code == 200
    assert makeup.json()["items"]

    exams = client.get("/api/v1/me/exams", headers=headers(student_portal["token_a"]))
    assert exams.status_code == 200
    assert {item["exam_type"] for item in exams.json()["items"]} == {"mid_term", "final_term"}
    assert "B-Hall" not in str(exams.json())


def test_exam_filter_invalid_filter_and_cancelled_makeup(student_portal):
    add_calendar_data(student_portal)
    client = student_portal["client"]
    assert (
        client.get(
            "/api/v1/me/exams?exam_type=mid_term", headers=headers(student_portal["token_a"])
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/me/exams?exam_type=unknown", headers=headers(student_portal["token_a"])
        ).status_code
        == 422
    )
    day = client.get(
        f"/api/v1/me/timetable/day?date={(date.today() + timedelta(days=1)).isoformat()}",
        headers=headers(student_portal["token_a"]),
    )
    assert day.status_code == 200
    assert day.json()["items"][0]["status"] == "cancelled"
    assert (
        client.get(
            "/api/v1/me/timetable/day?date=not-a-date", headers=headers(student_portal["token_a"])
        ).status_code
        == 422
    )


def test_query_count_is_fixed_with_more_sessions(student_portal):
    add_calendar_data(student_portal)
    db = student_portal["db_session"]
    engine = db.get_bind()

    def count_queries(path):
        queries = []

        def capture(_conn, _cursor, statement, _params, _context, _many):
            if statement.lstrip().upper().startswith("SELECT"):
                queries.append(statement)

        event.listen(engine, "before_cursor_execute", capture)
        try:
            response = student_portal["client"].get(
                path, headers=headers(student_portal["token_a"])
            )
        finally:
            event.remove(engine, "before_cursor_execute", capture)
        assert response.status_code == 200
        return len(queries)

    initial = count_queries("/api/v1/me/timetable/week")
    offering = student_portal["offerings"][("A", 1)]
    db.add_all(
        [
            ClassSession(
                tenant_id=student_portal["tenant_a"].id,
                course_offering_id=offering.id,
                weekday=weekday,
                start_time=time(16 + weekday, 0),
                end_time=time(17 + weekday, 0),
                room="Extra",
            )
            for weekday in range(2, 7)
        ]
    )
    db.commit()
    expanded = count_queries("/api/v1/me/timetable/week")
    assert initial == expanded
