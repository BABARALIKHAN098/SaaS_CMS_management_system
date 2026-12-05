from datetime import UTC, date, datetime, time

import pytest
from sqlalchemy.exc import IntegrityError

from app.academics.models import Course, CourseOffering, Enrollment, Program, Student, Term
from app.attendance.models import AttendanceRecord
from app.auth.models import AuditLog, RefreshToken, User
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, Exam, MakeupClass


def tenants(db_session):
    return db_session.query(Tenant).order_by(Tenant.slug).all()


def add_user(db_session, tenant_id, username="fictional-user"):
    user = User(
        tenant_id=tenant_id,
        username=username,
        password_hash="not-a-real-password",
    )
    db_session.add(user)
    db_session.flush()
    return user


def add_program(db_session, tenant_id, code="FIC-1"):
    program = Program(
        tenant_id=tenant_id,
        name="Fictional Studies",
        code=code,
        department_name="Fictional Department",
        total_terms=4,
    )
    db_session.add(program)
    db_session.flush()
    return program


def add_term(db_session, tenant_id, name="Fictional Term", current=False):
    term = Term(
        tenant_id=tenant_id,
        name=name,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 6, 1),
        is_current=current,
    )
    db_session.add(term)
    db_session.flush()
    return term


def add_course(db_session, tenant_id, code="FIC101"):
    course = Course(tenant_id=tenant_id, code=code, title="Fictional Course", credit_hours=3)
    db_session.add(course)
    db_session.flush()
    return course


def add_student(db_session, tenant_id, user, program, term, registration="FIC-001"):
    student = Student(
        tenant_id=tenant_id,
        user_id=user.id,
        registration_number=registration,
        full_name="Fictional Student",
        email="fictional@example.invalid",
        program_id=program.id,
        current_term_id=term.id,
    )
    db_session.add(student)
    db_session.flush()
    return student


def add_offering(db_session, tenant_id, course, term, section="A"):
    offering = CourseOffering(
        tenant_id=tenant_id,
        course_id=course.id,
        term_id=term.id,
        section=section,
        instructor_name="Fictional Instructor",
    )
    db_session.add(offering)
    db_session.flush()
    return offering


def add_enrollment(db_session, tenant_id, student, offering):
    enrollment = Enrollment(
        tenant_id=tenant_id,
        student_id=student.id,
        course_offering_id=offering.id,
        enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    db_session.add(enrollment)
    db_session.flush()
    return enrollment


def expect_integrity_error(db_session, row):
    db_session.add(row)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_tenant_slug_and_status_constraints(db_session):
    tenant_a, _ = tenants(db_session)
    expect_integrity_error(
        db_session,
        Tenant(name="Duplicate Slug", slug=tenant_a.slug, primary_color="#000000"),
    )
    expect_integrity_error(
        db_session,
        Tenant(name="Invalid Status", slug="bad-status", status="unknown", primary_color="#000000"),
    )


def test_user_username_and_role_constraints(db_session):
    tenant_a, _ = tenants(db_session)
    add_user(db_session, tenant_a.id)
    db_session.commit()
    expect_integrity_error(
        db_session,
        User(tenant_id=tenant_a.id, username="fictional-user", password_hash="x"),
    )
    expect_integrity_error(
        db_session,
        User(tenant_id=tenant_a.id, username="other", password_hash="x", role="admin"),
    )


def test_program_and_course_codes_are_unique_per_tenant(db_session):
    tenant_a, _ = tenants(db_session)
    add_program(db_session, tenant_a.id)
    db_session.commit()
    expect_integrity_error(
        db_session,
        Program(
            tenant_id=tenant_a.id,
            name="Duplicate Program",
            code="FIC-1",
            department_name="Fictional Department",
            total_terms=4,
        ),
    )
    add_course(db_session, tenant_a.id)
    db_session.commit()
    expect_integrity_error(
        db_session,
        Course(tenant_id=tenant_a.id, code="FIC101", title="Duplicate", credit_hours=3),
    )


def test_one_current_term_per_tenant(db_session):
    tenant_a, _ = tenants(db_session)
    add_term(db_session, tenant_a.id, "Current 1", current=True)
    db_session.commit()
    expect_integrity_error(
        db_session,
        Term(
            tenant_id=tenant_a.id,
            name="Current 2",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 6, 1),
            is_current=True,
        ),
    )


def test_student_uniqueness_and_tenant_consistent_foreign_keys(db_session):
    tenant_a, tenant_b = tenants(db_session)
    user_a = add_user(db_session, tenant_a.id)
    program_a = add_program(db_session, tenant_a.id)
    term_a = add_term(db_session, tenant_a.id)
    add_student(db_session, tenant_a.id, user_a, program_a, term_a)
    db_session.commit()

    expect_integrity_error(
        db_session,
        Student(
            tenant_id=tenant_a.id,
            user_id=user_a.id,
            registration_number="FIC-002",
            full_name="Fictional Duplicate",
            email="duplicate@example.invalid",
            program_id=program_a.id,
            current_term_id=term_a.id,
        ),
    )
    user_b = add_user(db_session, tenant_b.id)
    program_b = add_program(db_session, tenant_b.id)
    term_b = add_term(db_session, tenant_b.id)
    add_student(db_session, tenant_b.id, user_b, program_b, term_b)
    user_b2 = add_user(db_session, tenant_b.id, "fictional-user-2")
    db_session.commit()
    expect_integrity_error(
        db_session,
        Student(
            tenant_id=tenant_b.id,
            user_id=user_b2.id,
            registration_number="FIC-001",
            full_name="Fictional Duplicate Registration",
            email="duplicate-reg@example.invalid",
            program_id=program_b.id,
            current_term_id=term_b.id,
        ),
    )
    expect_integrity_error(
        db_session,
        Student(
            tenant_id=tenant_b.id,
            user_id=user_b.id,
            registration_number="FIC-BAD-PROGRAM",
            full_name="Cross Tenant Program",
            email="cross-program@example.invalid",
            program_id=program_a.id,
            current_term_id=term_b.id,
        ),
    )
    expect_integrity_error(
        db_session,
        Student(
            tenant_id=tenant_b.id,
            user_id=user_b.id,
            registration_number="FIC-BAD-TERM",
            full_name="Cross Tenant Term",
            email="cross-term@example.invalid",
            program_id=program_b.id,
            current_term_id=term_a.id,
        ),
    )
    expect_integrity_error(
        db_session,
        Student(
            tenant_id=tenant_b.id,
            user_id=user_a.id,
            registration_number="FIC-BAD",
            full_name="Cross Tenant",
            email="cross@example.invalid",
            program_id=program_b.id,
            current_term_id=term_b.id,
        ),
    )
    expect_integrity_error(
        db_session,
        Student(
            tenant_id=tenant_b.id,
            user_id=user_b2.id,
            registration_number="FIC-BAD-STATUS",
            full_name="Invalid Status Student",
            email="invalid-status@example.invalid",
            program_id=program_b.id,
            current_term_id=term_b.id,
            status="unknown",
        ),
    )


def test_offering_and_enrollment_uniqueness_and_status_constraints(db_session):
    tenant_a, _ = tenants(db_session)
    user = add_user(db_session, tenant_a.id)
    program = add_program(db_session, tenant_a.id)
    term = add_term(db_session, tenant_a.id)
    student = add_student(db_session, tenant_a.id, user, program, term)
    course = add_course(db_session, tenant_a.id)
    offering = add_offering(db_session, tenant_a.id, course, term)
    db_session.commit()
    expect_integrity_error(
        db_session,
        CourseOffering(
            tenant_id=tenant_a.id,
            course_id=course.id,
            term_id=term.id,
            section="A",
            instructor_name="Duplicate Offering",
        ),
    )

    add_enrollment(db_session, tenant_a.id, student, offering)
    db_session.commit()
    expect_integrity_error(
        db_session,
        Enrollment(
            tenant_id=tenant_a.id,
            student_id=student.id,
            course_offering_id=offering.id,
            enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )
    expect_integrity_error(
        db_session,
        Enrollment(
            tenant_id=tenant_a.id,
            student_id=student.id,
            course_offering_id=offering.id,
            status="invalid",
            enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )


def test_attendance_uniqueness_and_status_constraint(db_session):
    tenant_a, _ = tenants(db_session)
    user = add_user(db_session, tenant_a.id)
    program = add_program(db_session, tenant_a.id)
    term = add_term(db_session, tenant_a.id)
    student = add_student(db_session, tenant_a.id, user, program, term)
    course = add_course(db_session, tenant_a.id)
    offering = add_offering(db_session, tenant_a.id, course, term)
    enrollment = add_enrollment(db_session, tenant_a.id, student, offering)
    row = AttendanceRecord(
        tenant_id=tenant_a.id,
        enrollment_id=enrollment.id,
        class_date=date(2026, 2, 1),
        status="present",
    )
    db_session.add(row)
    db_session.commit()
    expect_integrity_error(
        db_session,
        AttendanceRecord(
            tenant_id=tenant_a.id,
            enrollment_id=enrollment.id,
            class_date=date(2026, 2, 1),
            status="absent",
        ),
    )
    expect_integrity_error(
        db_session,
        AttendanceRecord(
            tenant_id=tenant_a.id,
            enrollment_id=enrollment.id,
            class_date=date(2026, 2, 2),
            status="unknown",
        ),
    )


def test_authentication_and_audit_foreign_keys_stay_in_tenant(db_session):
    tenant_a, tenant_b = tenants(db_session)
    user_a = add_user(db_session, tenant_a.id)
    db_session.commit()
    expect_integrity_error(
        db_session,
        RefreshToken(
            tenant_id=tenant_b.id,
            user_id=user_a.id,
            token_hash="hash",
            expires_at=date(2026, 2, 1),
        ),
    )
    expect_integrity_error(
        db_session,
        AuditLog(tenant_id=tenant_b.id, user_id=user_a.id, action="login", resource="user"),
    )


def test_offering_enrollment_and_attendance_foreign_keys_stay_in_tenant(db_session):
    tenant_a, tenant_b = tenants(db_session)
    user_a = add_user(db_session, tenant_a.id, "fictional-a")
    program_a = add_program(db_session, tenant_a.id)
    term_a = add_term(db_session, tenant_a.id)
    student_a = add_student(db_session, tenant_a.id, user_a, program_a, term_a)
    course_a = add_course(db_session, tenant_a.id)
    offering_a = add_offering(db_session, tenant_a.id, course_a, term_a)
    add_enrollment(db_session, tenant_a.id, student_a, offering_a)

    user_b = add_user(db_session, tenant_b.id, "fictional-b")
    program_b = add_program(db_session, tenant_b.id)
    term_b = add_term(db_session, tenant_b.id)
    student_b = add_student(db_session, tenant_b.id, user_b, program_b, term_b)
    course_b = add_course(db_session, tenant_b.id)
    offering_b = add_offering(db_session, tenant_b.id, course_b, term_b)
    enrollment_b = add_enrollment(db_session, tenant_b.id, student_b, offering_b)
    db_session.commit()

    expect_integrity_error(
        db_session,
        CourseOffering(
            tenant_id=tenant_a.id,
            course_id=course_b.id,
            term_id=term_a.id,
            section="CROSS-COURSE",
            instructor_name="Fictional Instructor",
        ),
    )
    expect_integrity_error(
        db_session,
        CourseOffering(
            tenant_id=tenant_a.id,
            course_id=course_a.id,
            term_id=term_b.id,
            section="CROSS-TERM",
            instructor_name="Fictional Instructor",
        ),
    )
    expect_integrity_error(
        db_session,
        Enrollment(
            tenant_id=tenant_a.id,
            student_id=student_b.id,
            course_offering_id=offering_a.id,
            enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )
    expect_integrity_error(
        db_session,
        Enrollment(
            tenant_id=tenant_a.id,
            student_id=student_a.id,
            course_offering_id=offering_b.id,
            enrolled_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )
    expect_integrity_error(
        db_session,
        AttendanceRecord(
            tenant_id=tenant_a.id,
            enrollment_id=enrollment_b.id,
            class_date=date(2026, 3, 1),
            status="present",
        ),
    )


def test_timetable_constraints_reject_invalid_values_and_cross_tenant_links(db_session):
    tenant_a, tenant_b = tenants(db_session)
    user_a = add_user(db_session, tenant_a.id, "timetable-a")
    program_a = add_program(db_session, tenant_a.id)
    term_a = add_term(db_session, tenant_a.id)
    student_a = add_student(
        db_session, tenant_a.id, user_a, program_a, term_a, registration="TIME-A"
    )
    course_a = add_course(db_session, tenant_a.id)
    offering_a = add_offering(db_session, tenant_a.id, course_a, term_a)
    add_enrollment(db_session, tenant_a.id, student_a, offering_a)

    user_b = add_user(db_session, tenant_b.id, "timetable-b")
    program_b = add_program(db_session, tenant_b.id)
    term_b = add_term(db_session, tenant_b.id)
    student_b = add_student(
        db_session, tenant_b.id, user_b, program_b, term_b, registration="TIME-B"
    )
    course_b = add_course(db_session, tenant_b.id)
    offering_b = add_offering(db_session, tenant_b.id, course_b, term_b)
    add_enrollment(db_session, tenant_b.id, student_b, offering_b)
    db_session.commit()

    session = ClassSession(
        tenant_id=tenant_a.id,
        course_offering_id=offering_a.id,
        weekday=0,
        start_time=time(9),
        end_time=time(10),
    )
    db_session.add(session)
    db_session.commit()
    expect_integrity_error(
        db_session,
        ClassSession(
            tenant_id=tenant_a.id,
            course_offering_id=offering_a.id,
            weekday=0,
            start_time=time(9),
            end_time=time(10),
        ),
    )
    expect_integrity_error(
        db_session,
        ClassSession(
            tenant_id=tenant_a.id,
            course_offering_id=offering_b.id,
            weekday=1,
            start_time=time(9),
            end_time=time(10),
        ),
    )
    expect_integrity_error(
        db_session,
        ClassSession(
            tenant_id=tenant_a.id,
            course_offering_id=offering_a.id,
            weekday=2,
            start_time=time(11),
            end_time=time(10),
        ),
    )
    expect_integrity_error(
        db_session,
        MakeupClass(
            tenant_id=tenant_a.id,
            course_offering_id=offering_a.id,
            class_date=date(2026, 4, 3),
            start_time=time(9),
            end_time=time(10),
            reason="Fictional reason",
            status="unknown",
        ),
    )
    expect_integrity_error(
        db_session,
        Exam(
            tenant_id=tenant_a.id,
            course_offering_id=offering_a.id,
            exam_date=date(2026, 4, 4),
            start_time=time(9),
            end_time=time(10),
            exam_type="unknown",
        ),
    )
