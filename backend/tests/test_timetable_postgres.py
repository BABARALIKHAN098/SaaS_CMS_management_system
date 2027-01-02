import os
from datetime import UTC, date, datetime, time
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.academics.models import (
    Course,
    CourseOffering,
    Enrollment,
    Program,
    Student,
    Term,
)
from app.assignments.models import Assignment, Submission
from app.assignments.repository import AssignmentRepository
from app.auth.models import User
from app.course_resources.repository import CourseResourcesRepository
from app.events.repository import EventRepository, NoticeRepository, NotificationRepository
from app.fees.models import LedgerEntry
from app.fees.repository import LedgerRepository
from app.grades.repository import GradeRepository
from app.services.repository import ServicesRepository
from app.student_features.repository import CalendarRepository, PreferenceRepository
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, Exam, MakeupClass


@pytest.fixture
def postgres_session():
    database_url = os.getenv("TIMETABLE_POSTGRES_TEST_URL")
    if not database_url:
        pytest.skip("TIMETABLE_POSTGRES_TEST_URL is not configured")

    engine = create_engine(database_url)
    schema = f"timetable_test_{uuid4().hex}"
    connection = engine.connect()
    connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
    connection.commit()
    connection.exec_driver_sql(f'SET search_path TO "{schema}"')
    connection.commit()
    try:
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        with Session(connection) as session:
            yield session
    finally:
        connection.rollback()
        connection.exec_driver_sql(f'DROP SCHEMA "{schema}" CASCADE')
        connection.commit()
        connection.close()
        engine.dispose()


def _tenant_enrollment(session, slug):
    tenant = Tenant(name=f"Fictional {slug}", slug=slug, primary_color="#2244aa")
    session.add(tenant)
    session.flush()
    program = Program(
        tenant_id=tenant.id,
        name="Fictional Program",
        code=f"FIC-{slug}",
        department_name="Fictional Department",
        total_terms=4,
    )
    term = Term(
        tenant_id=tenant.id,
        name="Fictional Term",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        is_current=True,
    )
    user = User(
        tenant_id=tenant.id,
        username=f"FIC-{slug}",
        password_hash="not-a-real-password",
    )
    session.add_all((program, term, user))
    session.flush()
    student = Student(
        tenant_id=tenant.id,
        user_id=user.id,
        registration_number=f"FIC-{slug}",
        full_name="Fictional Student",
        email=f"{slug}@example.invalid",
        program_id=program.id,
        current_term_id=term.id,
    )
    course = Course(
        tenant_id=tenant.id,
        code=f"FIC{slug}",
        title="Fictional Course",
        credit_hours=3,
    )
    session.add_all((student, course))
    session.flush()
    offering = CourseOffering(
        tenant_id=tenant.id,
        course_id=course.id,
        term_id=term.id,
        section="A",
        instructor_name="Fictional Instructor",
    )
    session.add(offering)
    session.flush()
    enrollment = Enrollment(
        tenant_id=tenant.id,
        student_id=student.id,
        course_offering_id=offering.id,
        enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    session.add(enrollment)
    session.flush()
    return tenant, enrollment


def _expect_integrity_error(session, record):
    session.add(record)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_postgresql_enforces_timetable_constraints_and_tenant_foreign_keys(
    postgres_session,
):
    tenant_a, enrollment_a = _tenant_enrollment(postgres_session, "pg-a")
    tenant_b, enrollment_b = _tenant_enrollment(postgres_session, "pg-b")
    postgres_session.commit()

    _expect_integrity_error(
        postgres_session,
        ClassSession(
            tenant_id=tenant_a.id,
            course_offering_id=enrollment_b.course_offering_id,
            weekday=0,
            start_time=time(9),
            end_time=time(10),
        ),
    )
    _expect_integrity_error(
        postgres_session,
        ClassSession(
            tenant_id=tenant_a.id,
            course_offering_id=enrollment_a.course_offering_id,
            weekday=7,
            start_time=time(11),
            end_time=time(10),
        ),
    )
    _expect_integrity_error(
        postgres_session,
        MakeupClass(
            tenant_id=tenant_a.id,
            course_offering_id=enrollment_a.course_offering_id,
            class_date=date(2026, 4, 2),
            start_time=time(9),
            end_time=time(10),
            reason="Fictional rescheduling",
            status="unknown",
        ),
    )
    _expect_integrity_error(
        postgres_session,
        Exam(
            tenant_id=tenant_a.id,
            course_offering_id=enrollment_a.course_offering_id,
            exam_date=date(2026, 4, 3),
            start_time=time(9),
            end_time=time(10),
            exam_type="unknown",
        ),
    )


def test_postgresql_enforces_assignment_submission_composite_constraints(postgres_session):
    tenant_a, enrollment_a = _tenant_enrollment(postgres_session, "assign-a")
    tenant_b, enrollment_b = _tenant_enrollment(postgres_session, "assign-b")
    assignment = Assignment(
        tenant_id=tenant_a.id,
        course_offering_id=enrollment_a.course_offering_id,
        title="Fictional database assignment",
        description="A fictional PostgreSQL constraint test.",
        total_marks=10,
        starts_at=datetime(2026, 1, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 2, 1, tzinfo=UTC),
        availability="Available to enrolled students",
    )
    postgres_session.add(assignment)
    postgres_session.commit()

    _expect_integrity_error(
        postgres_session,
        Assignment(
            tenant_id=tenant_a.id,
            course_offering_id=enrollment_b.course_offering_id,
            title="Fictional cross-tenant assignment",
            description="Invalid tenant offering link.",
            total_marks=10,
            starts_at=datetime(2026, 1, 1, tzinfo=UTC),
            deadline_at=datetime(2026, 2, 1, tzinfo=UTC),
            availability="Available",
        ),
    )
    _expect_integrity_error(
        postgres_session,
        Submission(
            tenant_id=tenant_a.id,
            assignment_id=assignment.id,
            enrollment_id=enrollment_b.id,
            course_offering_id=enrollment_a.course_offering_id,
            file_name="fictional.pdf",
            file_size=4,
            file_content=b"%PDF",
        ),
    )

    valid_submission = Submission(
        tenant_id=tenant_a.id,
        assignment_id=assignment.id,
        enrollment_id=enrollment_a.id,
        course_offering_id=enrollment_a.course_offering_id,
        file_name="fictional.pdf",
        file_size=4,
        file_content=b"%PDF",
    )
    postgres_session.add(valid_submission)
    postgres_session.commit()
    _expect_integrity_error(
        postgres_session,
        Submission(
            tenant_id=tenant_a.id,
            assignment_id=assignment.id,
            enrollment_id=enrollment_a.id,
            course_offering_id=enrollment_a.course_offering_id,
            file_name="second.pdf",
            file_size=4,
            file_content=b"%PDF",
        ),
    )


def test_postgresql_assignment_list_query_plan(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "plan-a")
    postgres_session.add(
        Assignment(
            tenant_id=tenant.id,
            course_offering_id=enrollment.course_offering_id,
            title="Fictional query-plan assignment",
            total_marks=10,
            starts_at=datetime(2026, 1, 1, tzinfo=UTC),
            deadline_at=datetime(2026, 2, 1, tzinfo=UTC),
            availability="Available to enrolled students",
        )
    )
    postgres_session.commit()

    statement = (
        AssignmentRepository(postgres_session, tenant.id)
        ._student_assignments(enrollment.student_id, datetime(2026, 1, 15, tzinfo=UTC))
        .order_by(Assignment.deadline_at, Course.code, Assignment.title)
        .limit(20)
    )
    compiled = statement.compile(
        dialect=postgres_session.get_bind().dialect,
        compile_kwargs={"literal_binds": True},
    )
    plan = (
        postgres_session.execute(text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {compiled}"))
        .scalars()
        .all()
    )

    print("PostgreSQL assignment-list query plan:\n" + "\n".join(plan))
    assert plan
    assert any("Execution Time" in line for line in plan)


def test_postgresql_grades_query_plan(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "grade-plan")
    statement = GradeRepository(postgres_session, tenant.id)._courses(enrollment.student_id)
    compiled = statement.compile(
        dialect=postgres_session.get_bind().dialect, compile_kwargs={"literal_binds": True}
    )
    plan = (
        postgres_session.execute(text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {compiled}"))
        .scalars()
        .all()
    )
    print("PostgreSQL grades query plan:\n" + "\n".join(plan))
    assert any("Execution Time" in line for line in plan)


def test_postgresql_ledger_query_plan(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "ledger-plan")
    postgres_session.add(
        LedgerEntry(
            tenant_id=tenant.id,
            student_id=enrollment.student_id,
            entry_date=date(2026, 1, 1),
            description="Fictional ledger entry",
            debit_minor=120001,
        )
    )
    postgres_session.commit()
    tenant_id = tenant.id
    student_id = enrollment.student_id
    connection = postgres_session.connection()
    executed = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        executed.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", capture)
    try:
        repo = LedgerRepository(postgres_session, tenant_id)
        assert repo.summary(student_id)[0] == 120001
        total, rows = repo.list_entries(student_id, None, None, 0, 20)
        assert total == 1
        assert rows[0].balance_minor == 120001
    finally:
        event.remove(connection, "before_cursor_execute", capture)

    assert len(executed) == 3
    for statement, parameters in executed:
        plan = (
            connection.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + statement, parameters
            )
            .scalars()
            .all()
        )
        print("PostgreSQL ledger query plan:\n" + "\n".join(plan))
        assert any("Execution Time" in line for line in plan)


def test_postgresql_events_and_notices_query_plans(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "events-plan")
    tenant_id = tenant.id
    student_id = enrollment.student_id
    connection = postgres_session.connection()
    now = datetime.now(UTC)
    executed = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        executed.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", capture)
    try:
        EventRepository(postgres_session, tenant_id).published_events(now, False, 0, 20)
        NoticeRepository(postgres_session, tenant_id).announcements(student_id, now, 0, 20)
        NotificationRepository(postgres_session, tenant_id).inbox(student_id, 0, 20)
    finally:
        event.remove(connection, "before_cursor_execute", capture)

    assert len(executed) == 4
    for statement, parameters in executed:
        plan = (
            connection.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + statement, parameters
            )
            .scalars()
            .all()
        )
        print("PostgreSQL campus notice query plan:\n" + "\n".join(plan))
        assert any("Execution Time" in line for line in plan)


def test_postgresql_services_query_plans(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "services-plan")
    tenant_id = tenant.id
    student_id = enrollment.student_id
    repo = ServicesRepository(postgres_session, tenant_id)
    connection = postgres_session.connection()
    executed = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        executed.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", capture)
    try:
        repo.tickets(student_id, 0, 20)
        repo.search("fictional", 0, 20)
        repo.contacts()
    finally:
        event.remove(connection, "before_cursor_execute", capture)

    assert len(executed) == 3
    for statement, parameters in executed:
        plan = (
            connection.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + statement, parameters
            )
            .scalars()
            .all()
        )
        print("PostgreSQL student services query plan:\n" + "\n".join(plan))
        assert any("Execution Time" in line for line in plan)


def test_postgresql_course_resource_query_plans(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "resources-plan")
    tenant_id = tenant.id
    student_id = enrollment.student_id
    enrollment_id = enrollment.id
    course_offering_id = enrollment.course_offering_id
    repository = CourseResourcesRepository(postgres_session, tenant_id)
    connection = postgres_session.connection()
    executed = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        executed.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", capture)
    try:
        assert repository.enrolled_offering(student_id, enrollment_id) == course_offering_id
        repository.syllabus(course_offering_id)
        repository.materials(course_offering_id)
        repository.sessions(course_offering_id)
    finally:
        event.remove(connection, "before_cursor_execute", capture)

    assert len(executed) == 4
    for statement, parameters in executed:
        plan = (
            connection.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + statement, parameters
            )
            .scalars()
            .all()
        )
        print("PostgreSQL course resource query plan:\n" + "\n".join(plan))
        assert any("Execution Time" in line for line in plan)


def test_postgresql_calendar_and_preferences_query_plans(postgres_session):
    tenant, enrollment = _tenant_enrollment(postgres_session, "calendar-plan")
    tenant_id = tenant.id
    student_id = enrollment.student_id
    connection = postgres_session.connection()
    executed = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        executed.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", capture)
    try:
        CalendarRepository(postgres_session, tenant_id).events(None, None, 0, 20)
        PreferenceRepository(postgres_session, tenant_id).get_color_mode(student_id)
    finally:
        event.remove(connection, "before_cursor_execute", capture)

    assert len(executed) == 2
    for statement, parameters in executed:
        plan = (
            connection.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + statement, parameters
            )
            .scalars()
            .all()
        )
        print("PostgreSQL calendar or preference query plan:\n" + "\n".join(plan))
        assert any("Execution Time" in line for line in plan)
