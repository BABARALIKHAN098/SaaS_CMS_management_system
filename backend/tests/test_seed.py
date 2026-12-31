from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.academics.models import (
    Course,
    CourseOffering,
    Enrollment,
    Program,
    Student,
    Term,
)
from app.assignments.models import Assignment, Submission
from app.attendance.models import AttendanceAudit, AttendanceRecord, AttendanceSession
from app.auth.models import User
from app.course_resources.models import CourseMaterial, CourseSyllabus, OnlineSession
from app.events.models import Announcement, CampusEvent, Notification
from app.faculty.models import FacultyProfile, Instructor
from app.fees.models import LedgerEntry
from app.grades.models import Assessment, AssessmentResult, CourseResult, GradeScale
from app.grades.repository import GradeRepository
from app.scripts.seed import seed_demo_data
from app.services.models import HelpMessage, HelpTicket, LibraryItem, OfficeContact, TenantModule
from app.student_features.models import AcademicCalendarEvent
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, Exam, MakeupClass


def row_counts(session, tenant_id):
    models = (
        Program,
        Term,
        Course,
        CourseOffering,
        Student,
        User,
        FacultyProfile,
        Instructor,
        Enrollment,
        ClassSession,
        MakeupClass,
        Exam,
        Assignment,
        Submission,
        AttendanceRecord,
        AttendanceSession,
        AttendanceAudit,
        LedgerEntry,
        CampusEvent,
        Announcement,
        Notification,
        AcademicCalendarEvent,
        CourseMaterial,
        CourseSyllabus,
        OnlineSession,
        HelpTicket,
        HelpMessage,
        LibraryItem,
        OfficeContact,
        TenantModule,
        Assessment,
        AssessmentResult,
        CourseResult,
        GradeScale,
    )
    return {
        model.__tablename__: len(
            session.scalars(select(model.id).where(model.tenant_id == tenant_id)).all()
        )
        for model in models
    }


def test_seed_rebuilds_expected_rows_for_both_tenants(db_session):
    separate_tenant = db_session.scalar(select(Tenant).where(Tenant.slug == "test-a"))
    separate_event = AcademicCalendarEvent(
        tenant_id=separate_tenant.id,
        title="Preserved campus date",
        category="holiday",
        starts_on=date(2026, 1, 1),
        ends_on=date(2026, 1, 1),
    )
    db_session.add(separate_event)
    engine = db_session.get_bind()
    db_session.commit()
    seed_demo_data(engine, "throwaway-test-password")
    tenants = db_session.scalars(
        select(Tenant).where(Tenant.slug.in_(("demo-a", "demo-b"))).order_by(Tenant.slug)
    ).all()
    assert [tenant.slug for tenant in tenants] == ["demo-a", "demo-b"]
    counts = {tenant.slug: row_counts(db_session, tenant.id) for tenant in tenants}

    expected = {
        "programs": 2,
        "terms": 2,
        "courses": 8,
        "course_offerings": 9,
        "students": 10,
        "users": 14,
        "faculty_profiles": 4,
        "course_offering_instructors": 10,
        "enrollments": 65,
        "attendance_records": 1100,
        "class_sessions": 19,
        "makeup_classes": 8,
        "attendance_sessions": 12,
        "attendance_audit_log": 83,
        "exams": 14,
        "assignments": 8,
        "submissions": 8,
        "assessments": 2,
        "assessment_results": 13,
        "course_results": 10,
        "grade_scale": 5,
        "ledger_entries": 27,
        "events": 1,
        "announcements": 1,
        "notifications": 1,
        "help_tickets": 1,
        "help_ticket_messages": 1,
        "library_items": 1,
        "office_contacts": 1,
        "tenant_modules": 1,
        "course_materials": 3,
        "course_syllabi": 1,
        "online_class_sessions": 1,
        "academic_calendar_events": 4,
    }
    assert counts == {"demo-a": expected, "demo-b": expected}
    for tenant in tenants:
        submissions = db_session.scalars(
            select(Submission).where(Submission.tenant_id == tenant.id)
        ).all()
        assert {submission.status for submission in submissions} == {"submitted", "graded"}
        assert all(submission.file_content.startswith(b"%PDF-") for submission in submissions)
        tenant_assignments = db_session.scalars(
            select(Assignment).where(Assignment.tenant_id == tenant.id)
        ).all()
        assert {assignment.assignment_type for assignment in tenant_assignments} == {
            "assignment",
            "quiz",
            "project",
        }
        assert sum(assignment.brief_content is not None for assignment in tenant_assignments) == 1
        students = db_session.scalars(select(Student).where(Student.tenant_id == tenant.id)).all()
        first_student = min(students, key=lambda student: student.registration_number)
        previous_term = db_session.scalar(
            select(Term).where(Term.tenant_id == tenant.id, Term.is_current.is_(False))
        )
        repository = GradeRepository(db_session, tenant.id)
        assert repository.compare_classmates(first_student.id, previous_term.id, date.today()) == (
            Decimal("4"),
            Decimal("4"),
            0,
            4,
        )
        tenant.grade_comparison_minimum = 6
        db_session.flush()
        assert (
            repository.compare_classmates(first_student.id, previous_term.id, date.today()) is None
        )
        tenant.grade_comparison_minimum = 5
        below_minimum = 0
        for student in students:
            enrollments = db_session.scalars(
                select(Enrollment).where(
                    Enrollment.student_id == student.id, Enrollment.status == "enrolled"
                )
            ).all()
            for enrollment in enrollments:
                statuses = db_session.scalars(
                    select(AttendanceRecord.status).where(
                        AttendanceRecord.enrollment_id == enrollment.id
                    )
                ).all()
                assert 20 <= len(statuses) <= 30
                if sum(status == "present" for status in statuses) / len(statuses) < 0.75:
                    below_minimum += 1
                    break
        assert below_minimum == 2

    db_session.commit()
    seed_demo_data(engine, "throwaway-test-password")
    db_session.expire_all()
    assert set(db_session.scalars(select(Tenant.slug))) == {"demo-a", "demo-b", "test-a", "test-b"}
    rebuilt = {
        tenant.slug: row_counts(db_session, tenant.id)
        for tenant in db_session.scalars(
            select(Tenant).where(Tenant.slug.in_(("demo-a", "demo-b")))
        ).all()
    }
    assert rebuilt == counts
    assert db_session.get(AcademicCalendarEvent, separate_event.id).title == "Preserved campus date"
