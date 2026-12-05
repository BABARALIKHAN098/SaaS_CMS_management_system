from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import event, select
from test_auth import auth_client, login, seed_auth_fixture

from app.academics.models import Course, CourseOffering, Enrollment, Term
from app.attendance.calculations import calculate_attendance
from app.attendance.models import AttendanceRecord


@pytest.fixture
def student_portal(db_session):
    return build_student_portal(db_session)


def build_student_portal(db_session):
    (
        tenant_a,
        tenant_b,
        user_a,
        user_a2,
        user_b,
        student_a,
        student_a2,
        student_b,
    ) = seed_auth_fixture(db_session)

    term_a = db_session.scalar(
        select(Term).where(Term.tenant_id == tenant_a.id, Term.is_current.is_(True))
    )
    term_b = db_session.scalar(
        select(Term).where(Term.tenant_id == tenant_b.id, Term.is_current.is_(True))
    )
    courses = {}
    offerings = {}
    for tenant, term, suffix in ((tenant_a, term_a, "A"), (tenant_b, term_b, "B")):
        for index in range(1, 4):
            course = Course(
                tenant_id=tenant.id,
                code=f"FIC{index:03d}",
                title=f"Fictional Course {index}",
                credit_hours=3,
                description=f"Fictional description {index}",
            )
            db_session.add(course)
            db_session.flush()
            offering = CourseOffering(
                tenant_id=tenant.id,
                course_id=course.id,
                term_id=term.id,
                section="A",
                instructor_name=f"Fictional Instructor {suffix}{index}",
                room=f"Fictional Room {suffix}{index}",
                schedule_note=f"Fictional schedule {suffix}{index}",
            )
            db_session.add(offering)
            db_session.flush()
            courses[(suffix, index)] = course
            offerings[(suffix, index)] = offering
    for index in (1, 2):
        source = offerings[("A", index)]
        alternative = CourseOffering(
            tenant_id=tenant_a.id,
            course_id=source.course_id,
            term_id=source.term_id,
            section="B",
            instructor_name=f"Fictional Instructor A{index}B",
        )
        db_session.add(alternative)
        db_session.flush()
        offerings[("A", index, "B")] = alternative

    other_term = Term(
        tenant_id=tenant_a.id,
        name="Fictional Previous Term",
        start_date=date(2025, 1, 1),
        end_date=date(2025, 6, 1),
        is_current=False,
    )
    db_session.add(other_term)
    db_session.flush()

    enrollments = {}
    enrollment_specs = (
        ("a1-enrolled", tenant_a, student_a, offerings[("A", 1)], "enrolled"),
        ("a1-threshold", tenant_a, student_a, offerings[("A", 2)], "enrolled"),
        ("a1-no-classes", tenant_a, student_a, offerings[("A", 3)], "enrolled"),
        ("a1-completed", tenant_a, student_a, offerings[("A", 1, "B")], "completed"),
        ("a1-dropped", tenant_a, student_a, offerings[("A", 2, "B")], "dropped"),
        ("a2-owned", tenant_a, student_a2, offerings[("A", 1)], "enrolled"),
        ("b1-owned", tenant_b, student_b, offerings[("B", 1)], "enrolled"),
    )
    for key, tenant, student, offering, status in enrollment_specs:
        enrollment = Enrollment(
            tenant_id=tenant.id,
            student_id=student.id,
            course_offering_id=offering.id,
            status=status,
            enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
        db_session.add(enrollment)
        db_session.flush()
        enrollments[key] = enrollment

    for index, status in enumerate(
        ["present"] * 6 + ["late", "absent", "absent", "absent", "leave", "leave"]
    ):
        db_session.add(
            AttendanceRecord(
                tenant_id=tenant_a.id,
                enrollment_id=enrollments["a1-enrolled"].id,
                class_date=date(2026, 4, 1) - timedelta(days=index),
                status=status,
                remarks=f"Fictional remark {index}",
            )
        )
    for index, status in enumerate(["present"] * 3 + ["absent"]):
        db_session.add(
            AttendanceRecord(
                tenant_id=tenant_a.id,
                enrollment_id=enrollments["a1-threshold"].id,
                class_date=date(2026, 4, 1) - timedelta(days=index),
                status=status,
            )
        )
    db_session.add(
        AttendanceRecord(
            tenant_id=tenant_a.id,
            enrollment_id=enrollments["a1-no-classes"].id,
            class_date=date(2026, 4, 1),
            status="leave",
        )
    )
    for index, status in enumerate(["present", "late", "absent"]):
        db_session.add(
            AttendanceRecord(
                tenant_id=tenant_b.id,
                enrollment_id=enrollments["b1-owned"].id,
                class_date=date(2026, 4, 1) - timedelta(days=index),
                status=status,
            )
        )
    db_session.commit()
    client = auth_client(db_session)
    token_a = login(client).json()["access_token"]
    token_a2 = login(client, username=user_a2.username).json()["access_token"]
    token_b = login(client, "demo-b", user_b.username).json()["access_token"]
    return {
        "client": client,
        "db_session": db_session,
        "tenant_a": tenant_a,
        "tenant_b": tenant_b,
        "student_a": student_a,
        "student_a2": student_a2,
        "student_b": student_b,
        "token_a": token_a,
        "token_a2": token_a2,
        "token_b": token_b,
        "courses": courses,
        "offerings": offerings,
        "enrollments": enrollments,
        "other_term": other_term,
    }


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_enrollment_defaults_filters_and_empty_results(student_portal):
    client = student_portal["client"]
    response = client.get("/api/v1/me/enrollments", headers=headers(student_portal["token_a"]))

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert {item["status"] for item in body["items"]} == {"enrolled"}
    assert {item["course_code"] for item in body["items"]} == {"FIC001", "FIC002", "FIC003"}

    for status in ("completed", "dropped"):
        filtered = client.get(
            f"/api/v1/me/enrollments?status={status}",
            headers=headers(student_portal["token_a"]),
        )
        assert filtered.status_code == 200
        assert filtered.json()["total"] == 1
        assert filtered.json()["items"][0]["status"] == status

    other_term = client.get(
        f"/api/v1/me/enrollments?term_id={student_portal['other_term'].id}",
        headers=headers(student_portal["token_a"]),
    )
    assert other_term.status_code == 200
    assert other_term.json()["total"] == 0

    term_b = student_portal["db_session"].scalar(
        select(Term).where(
            Term.tenant_id == student_portal["tenant_b"].id,
            Term.is_current.is_(True),
        )
    )
    assert term_b is not None
    cross_tenant_term = client.get(
        f"/api/v1/me/enrollments?term_id={term_b.id}",
        headers=headers(student_portal["token_a"]),
    )
    assert cross_tenant_term.status_code == 200
    assert cross_tenant_term.json()["total"] == 0

    empty = client.get(
        "/api/v1/me/enrollments?page=99",
        headers=headers(student_portal["token_a"]),
    )
    assert empty.status_code == 200
    assert empty.json()["items"] == []

    db_session = student_portal["db_session"]
    current_term = db_session.scalar(
        select(Term).where(
            Term.tenant_id == student_portal["tenant_a"].id,
            Term.is_current.is_(True),
        )
    )
    assert current_term is not None
    current_term.is_current = False
    db_session.commit()
    no_term_rows = client.get(
        "/api/v1/me/enrollments",
        headers=headers(student_portal["token_a"]),
    )
    assert no_term_rows.status_code == 200
    assert no_term_rows.json()["total"] == 0


def test_enrollment_detail_own_and_foreign_ids(student_portal):
    client = student_portal["client"]
    own = student_portal["enrollments"]["a1-enrolled"]
    other_student = student_portal["enrollments"]["a2-owned"]
    other_tenant = student_portal["enrollments"]["b1-owned"]

    response = client.get(
        f"/api/v1/me/enrollments/{own.id}",
        headers=headers(student_portal["token_a"]),
    )
    assert response.status_code == 200
    assert response.json()["description"] == "Fictional description 1"
    assert response.json()["schedule_note"] == "Fictional schedule A1"
    assert response.json()["enrolled_at"].endswith(("Z", "+00:00"))

    for enrollment in (other_student, other_tenant):
        response = client.get(
            f"/api/v1/me/enrollments/{enrollment.id}",
            headers=headers(student_portal["token_a"]),
        )
        assert response.status_code == 404

    malformed = client.get(
        "/api/v1/me/enrollments/not-a-uuid",
        headers=headers(student_portal["token_a"]),
    )
    assert malformed.status_code == 422

    malformed_attendance_id = client.get(
        "/api/v1/me/attendance/not-a-uuid",
        headers=headers(student_portal["token_a"]),
    )
    assert malformed_attendance_id.status_code == 422


def test_attendance_summary_counts_leave_late_threshold_and_no_classes(student_portal):
    client = student_portal["client"]
    response = client.get("/api/v1/me/attendance", headers=headers(student_portal["token_a"]))

    assert response.status_code == 200
    assert response.json()["minimum_percent"] == 75
    assert set(response.json()) == {"items", "page", "page_size", "total", "minimum_percent"}
    items = {item["course_code"]: item for item in response.json()["items"]}
    mixed = items["FIC001"]
    assert mixed["total_classes"] == 10
    assert mixed["present"] == 6
    assert mixed["late"] == 1
    assert mixed["absent"] == 3
    assert mixed["leave"] == 2
    assert mixed["percent"] == 70.0
    assert mixed["at_risk"] is True

    threshold = items["FIC002"]
    assert threshold["percent"] == 75.0
    assert threshold["at_risk"] is False

    no_countable = items["FIC003"]
    assert no_countable["percent"] is None
    assert no_countable["at_risk"] is False
    assert no_countable["total_classes"] == 0
    assert no_countable["leave"] == 1

    offering_filter = client.get(
        "/api/v1/me/attendance",
        params={"course_offering_id": student_portal["offerings"][("A", 2)].id},
        headers=headers(student_portal["token_a"]),
    )
    assert offering_filter.status_code == 200
    assert offering_filter.json()["total"] == 1
    assert offering_filter.json()["items"][0]["course_code"] == "FIC002"

    foreign_offering_filter = client.get(
        "/api/v1/me/attendance",
        params={"course_offering_id": student_portal["offerings"][("B", 1)].id},
        headers=headers(student_portal["token_a"]),
    )
    assert foreign_offering_filter.status_code == 200
    assert foreign_offering_filter.json()["items"] == []
    assert foreign_offering_filter.json()["total"] == 0


def test_attendance_percentage_just_below_threshold_is_at_risk():
    summary = calculate_attendance(
        present=749,
        late=0,
        absent=251,
        leave=20,
        minimum_percent=75,
    )

    assert summary.total_classes == 1000
    assert summary.percent == 74.9
    assert summary.at_risk is True


def test_attendance_detail_dates_pagination_and_foreign_ids(student_portal):
    client = student_portal["client"]
    own = student_portal["enrollments"]["a1-enrolled"]
    other_student = student_portal["enrollments"]["a2-owned"]
    other_tenant = student_portal["enrollments"]["b1-owned"]
    response = client.get(
        f"/api/v1/me/attendance/{own.id}?page=1&page_size=3",
        headers=headers(student_portal["token_a"]),
    )
    assert response.status_code == 200
    assert response.json()["total"] == 12
    assert len(response.json()["items"]) == 3
    assert response.json()["items"][0]["class_date"] > response.json()["items"][-1]["class_date"]

    date_filter = client.get(
        f"/api/v1/me/attendance/{own.id}?from_date=2026-03-29&to_date=2026-03-31",
        headers=headers(student_portal["token_a"]),
    )
    assert date_filter.status_code == 200
    assert date_filter.json()["total"] == 3

    for enrollment in (other_student, other_tenant):
        response = client.get(
            f"/api/v1/me/attendance/{enrollment.id}",
            headers=headers(student_portal["token_a"]),
        )
        assert response.status_code == 404


@pytest.mark.parametrize(
    "query,status_code",
    [
        ("page=0", 422),
        ("page=-1", 422),
        ("page_size=0", 422),
        ("page_size=-1", 422),
        ("page_size=101", 422),
        ("page=not-a-number", 422),
        ("page_size=not-a-number", 422),
        ("from_date=not-a-date", 422),
        ("from_date=2026-04-01&to_date=2026-03-01", 422),
        ("course_offering_id=not-a-uuid", 422),
    ],
)
def test_pagination_and_query_validation(student_portal, query, status_code):
    endpoint = "/api/v1/me/attendance"
    if "from_date" in query:
        enrollment_id = student_portal["enrollments"]["a1-enrolled"].id
        endpoint = f"/api/v1/me/attendance/{enrollment_id}"
    response = student_portal["client"].get(
        f"{endpoint}?{query}",
        headers=headers(student_portal["token_a"]),
    )
    assert response.status_code == status_code


@pytest.mark.parametrize(
    "query",
    [
        "page=0",
        "page=-1",
        "page=not-a-number",
        "page_size=0",
        "page_size=-1",
        "page_size=101",
        "page_size=not-a-number",
        "term_id=not-a-uuid",
        "status=unknown",
    ],
)
def test_enrollment_pagination_and_filter_validation(student_portal, query):
    response = student_portal["client"].get(
        f"/api/v1/me/enrollments?{query}",
        headers=headers(student_portal["token_a"]),
    )
    assert response.status_code == 422


def test_theme_is_limited_to_public_tenant_fields(student_portal):
    client = student_portal["client"]
    expected = {
        "name": "Fictional University A",
        "logo_url": None,
        "primary_color": "#2563EB",
        "login_background_url": None,
    }
    response_a = client.get("/api/v1/me/theme", headers=headers(student_portal["token_a"]))
    response_b = client.get("/api/v1/me/theme", headers=headers(student_portal["token_b"]))

    assert response_a.status_code == 200
    assert response_a.json() == expected
    assert set(response_a.json()) == set(expected)
    assert response_b.json()["name"] == "Fictional University B"
    assert response_b.json()["primary_color"] == "#16A34A"


def test_dashboard_uses_combined_attendance_and_handles_no_current_term(student_portal):
    client = student_portal["client"]
    response = client.get("/api/v1/me/dashboard", headers=headers(student_portal["token_a"]))
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Fictional Student A01"
    assert body["enrolled_courses"] == 3
    assert body["overall_attendance_percent"] == 71.4
    assert body["current_term_name"] == "Fictional Term A"
    assert body["at_risk_courses"] == [
        {
            "enrollment_id": str(student_portal["enrollments"]["a1-enrolled"].id),
            "course_code": "FIC001",
            "title": "Fictional Course 1",
            "percent": 70.0,
        }
    ]

    db_session = student_portal["db_session"]
    current_term_b = db_session.scalar(
        select(Term).where(
            Term.tenant_id == student_portal["tenant_b"].id,
            Term.is_current.is_(True),
        )
    )
    assert current_term_b is not None
    current_term_b.is_current = False
    db_session.commit()
    no_term = client.get(
        "/api/v1/me/dashboard",
        headers=headers(student_portal["token_b"]),
    )
    assert no_term.status_code == 200
    assert no_term.json()["current_term_name"] is None
    assert no_term.json()["enrolled_courses"] == 0
    assert no_term.json()["at_risk_courses"] == []


def test_dashboard_student_without_enrollments_has_empty_summary(student_portal):
    db_session = student_portal["db_session"]
    student_a2 = student_portal["student_a2"]
    for enrollment in student_portal["enrollments"].values():
        if enrollment.student_id == student_a2.id:
            enrollment.status = "dropped"
    db_session.commit()

    response = student_portal["client"].get(
        "/api/v1/me/dashboard",
        headers=headers(student_portal["token_a2"]),
    )
    assert response.status_code == 200
    assert response.json()["enrolled_courses"] == 0
    assert response.json()["overall_attendance_percent"] is None
    assert response.json()["at_risk_courses"] == []


def test_dashboard_query_count_stays_fixed_as_courses_increase(student_portal):
    db_session = student_portal["db_session"]
    engine = db_session.get_bind()
    tenant_a_id = student_portal["tenant_a"].id
    student_a_id = student_portal["student_a"].id

    def count_selects():
        statements = []

        def capture_select(_conn, _cursor, statement, _params, _context, _many):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)

        db_session.expunge_all()
        event.listen(engine, "before_cursor_execute", capture_select)
        try:
            response = student_portal["client"].get(
                "/api/v1/me/dashboard",
                headers=headers(student_portal["token_a"]),
            )
        finally:
            event.remove(engine, "before_cursor_execute", capture_select)
        assert response.status_code == 200
        return statements

    initial_statements = count_selects()
    term = db_session.scalar(
        select(Term).where(
            Term.tenant_id == tenant_a_id,
            Term.is_current.is_(True),
        )
    )
    assert term is not None
    course = Course(
        tenant_id=tenant_a_id,
        code="FIC004",
        title="Fictional Course 4",
        credit_hours=3,
    )
    db_session.add(course)
    db_session.flush()
    offering = CourseOffering(
        tenant_id=tenant_a_id,
        course_id=course.id,
        term_id=term.id,
        section="A",
        instructor_name="Fictional Instructor A4",
    )
    db_session.add(offering)
    db_session.flush()
    db_session.add(
        Enrollment(
            tenant_id=tenant_a_id,
            student_id=student_a_id,
            course_offering_id=offering.id,
            status="enrolled",
            enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
    )
    db_session.commit()
    expanded_statements = count_selects()

    assert len(initial_statements) == 5
    assert len(expanded_statements) == len(initial_statements)
    print(
        "dashboard SELECT count for 3 versus 4 courses: "
        f"{len(initial_statements)} -> {len(expanded_statements)}"
    )
    print("dashboard query SQL:")
    for statement in expanded_statements:
        print(statement)


def test_oversized_query_string_is_rejected(student_portal):
    response = student_portal["client"].get(
        f"/api/v1/me/attendance?filter={'x' * 2100}",
        headers=headers(student_portal["token_a"]),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"


def test_student_openapi_documents_routes_models_and_error_shape(student_portal):
    schema = student_portal["client"].get("/openapi.json").json()
    paths = (
        "/api/v1/me",
        "/api/v1/me/enrollments",
        "/api/v1/me/enrollments/{enrollment_id}",
        "/api/v1/me/attendance",
        "/api/v1/me/attendance/{enrollment_id}",
        "/api/v1/me/theme",
        "/api/v1/me/dashboard",
    )
    for path in paths:
        operation = schema["paths"][path]["get"]
        assert operation["summary"]
        assert "200" in operation["responses"]
        assert "401" in operation["responses"]
        assert "422" in operation["responses"]
    error_schema = schema["components"]["schemas"]["ErrorResponse"]
    assert set(error_schema["properties"]) == {"code", "message", "request_id"}
