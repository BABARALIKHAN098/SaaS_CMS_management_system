from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from io import BytesIO
from uuid import NAMESPACE_URL, UUID, uuid5

from argon2 import PasswordHasher
from pypdf import PdfWriter
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment, Program, Student, Term
from app.assignments.models import Assignment, GradingAudit, Submission
from app.assignments.pdf import validate_pdf
from app.attendance.models import AttendanceAudit, AttendanceRecord, AttendanceSession
from app.auth.models import AuditLog, RefreshToken, User
from app.core.config import settings
from app.course_resources.models import CourseMaterial, CourseSyllabus, OnlineSession
from app.events.models import Announcement, CampusEvent, Notification
from app.faculty.models import FacultyProfile, Instructor
from app.fees.models import LedgerEntry
from app.grades.models import Assessment, AssessmentResult, CourseResult, GradeScale
from app.services.models import HelpMessage, HelpTicket, LibraryItem, OfficeContact, TenantModule
from app.student_features.models import AcademicCalendarEvent
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, Exam, MakeupClass

COURSE_CODES = ("FIC101", "FIC102", "FIC201", "FIC202", "FIC301", "FIC302", "FIC401", "FIC402")
TENANTS = (
    ("demo-a", "Demo University A", "#2563EB", "A"),
    ("demo-b", "Demo University B", "#16A34A", "B"),
)


def stable_id(tenant_slug: str, kind: str, value: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"student-portal:{tenant_slug}:{kind}:{value}")


def seed_demo_data(engine: Engine, demo_password: str) -> None:
    now = datetime.now(UTC)
    today = now.date()
    hasher = PasswordHasher()
    pdf_writer = PdfWriter()
    pdf_writer.add_blank_page(width=72, height=72)
    sample_pdf = BytesIO()
    pdf_writer.write(sample_pdf)
    sample_pdf_bytes = sample_pdf.getvalue()
    validate_pdf(sample_pdf_bytes)
    with Session(engine) as session, session.begin():
        demo_slugs = tuple(slug for slug, *_ in TENANTS)
        demo_ids = select(Tenant.id).where(Tenant.slug.in_(demo_slugs))
        for model in (
            AttendanceAudit,
            AttendanceRecord,
            AttendanceSession,
            GradingAudit,
            Submission,
            Assignment,
            Instructor,
            FacultyProfile,
            AcademicCalendarEvent,
            CourseMaterial,
            CourseSyllabus,
            OnlineSession,
            HelpMessage,
            HelpTicket,
            LibraryItem,
            OfficeContact,
            TenantModule,
            Notification,
            Announcement,
            CampusEvent,
            LedgerEntry,
            AssessmentResult,
            Assessment,
            CourseResult,
            GradeScale,
            Exam,
            MakeupClass,
            ClassSession,
            RefreshToken,
            AuditLog,
            Enrollment,
            CourseOffering,
            Student,
            Course,
            Term,
            Program,
            User,
            Tenant,
        ):
            tenant_column = Tenant.id if model is Tenant else model.tenant_id
            session.execute(delete(model).where(tenant_column.in_(demo_ids)))

        for slug, tenant_name, color, short_code in TENANTS:
            tenant_id = stable_id(slug, "tenant", slug)
            tenant = Tenant(
                id=tenant_id,
                name=tenant_name,
                slug=slug,
                primary_color=color,
                attendance_minimum_percent=75,
                attendance_enabled_at=datetime.combine(today, time.min, UTC),
                timezone="UTC",
            )
            session.add(tenant)
            session.flush()

            programs = []
            for index in range(2):
                program = Program(
                    id=stable_id(slug, "program", str(index)),
                    tenant_id=tenant_id,
                    name=f"Fictional Program {index + 1}",
                    code=f"FIC-P{index + 1}",
                    department_name=f"Fictional Department {index + 1}",
                    total_terms=8,
                )
                programs.append(program)
                session.add(program)

            current_term = Term(
                id=stable_id(slug, "term", "current"),
                tenant_id=tenant_id,
                name="Fictional Current Term",
                start_date=today - timedelta(days=90),
                end_date=today + timedelta(days=90),
                is_current=True,
            )
            previous_term = Term(
                id=stable_id(slug, "term", "previous"),
                tenant_id=tenant_id,
                name="Fictional Previous Term",
                start_date=today - timedelta(days=270),
                end_date=today - timedelta(days=100),
                is_current=False,
            )
            session.add_all((current_term, previous_term))
            session.flush()

            for key, title, category, starts_on, ends_on in (
                (
                    "term",
                    "Fictional term dates",
                    "term",
                    current_term.start_date,
                    current_term.end_date,
                ),
                (
                    "holiday",
                    "Fictional campus holiday",
                    "holiday",
                    today + timedelta(days=7),
                    today + timedelta(days=7),
                ),
                (
                    "registration",
                    "Fictional registration window",
                    "registration",
                    today + timedelta(days=10),
                    today + timedelta(days=17),
                ),
                (
                    "deadline",
                    "Fictional academic deadline",
                    "deadline",
                    today + timedelta(days=20),
                    today + timedelta(days=20),
                ),
            ):
                session.add(
                    AcademicCalendarEvent(
                        id=stable_id(slug, "calendar", key),
                        tenant_id=tenant_id,
                        title=title,
                        category=category,
                        starts_on=starts_on,
                        ends_on=ends_on,
                    )
                )
            courses = []
            for index, code in enumerate(COURSE_CODES):
                course = Course(
                    id=stable_id(slug, "course", code),
                    tenant_id=tenant_id,
                    code=code,
                    title=f"Fictional Course {index + 1:02d}",
                    credit_hours=3,
                    description="Fictional demonstration course.",
                )
                courses.append(course)
                session.add(course)
            session.flush()

            staff = []
            for number in range(1, 5):
                username = f"faculty{number:02d}"
                account = User(
                    id=stable_id(slug, "user", username),
                    tenant_id=tenant_id,
                    username=username,
                    password_hash=hasher.hash(demo_password),
                    role="faculty",
                )
                session.add(account)
                session.flush()
                profile = FacultyProfile(
                    id=stable_id(slug, "faculty", username),
                    tenant_id=tenant_id,
                    user_id=account.id,
                    employee_number=f"FAC-{number:03d}",
                    full_name=f"Fictional Instructor {number:02d}",
                    email=f"{username}@{slug}.example.test",
                    department_name="Computing",
                    designation="Lecturer",
                    status="active",
                )
                session.add(profile)
                staff.append(profile)
            session.flush()

            offerings = []
            for index, course in enumerate(courses):
                offering = CourseOffering(
                    id=stable_id(slug, "offering", course.code),
                    tenant_id=tenant_id,
                    course_id=course.id,
                    term_id=current_term.id,
                    section="A",
                    instructor_name=staff[index % 3].full_name,
                    room=f"Demo Room {index + 1:02d}",
                    schedule_note="Fictional schedule",
                )
                offerings.append(offering)
                session.add(offering)
            session.flush()

            introductory_offering = offerings[0]
            folder = CourseMaterial(
                tenant_id=tenant_id,
                course_offering_id=introductory_offering.id,
                kind="folder",
                title="Week one",
            )
            session.add(folder)
            session.flush()
            session.add_all(
                [
                    CourseSyllabus(
                        tenant_id=tenant_id,
                        course_offering_id=introductory_offering.id,
                        overview="Introduction to the fictional course.",
                        outcomes="Identify and explain the foundational topics.",
                        grading="Coursework and final assessment.",
                    ),
                    CourseMaterial(
                        tenant_id=tenant_id,
                        course_offering_id=introductory_offering.id,
                        parent_id=folder.id,
                        kind="pdf",
                        title="Fictional study guide",
                        file_name="fictional-study-guide.pdf",
                        file_content=sample_pdf_bytes,
                    ),
                    CourseMaterial(
                        tenant_id=tenant_id,
                        course_offering_id=introductory_offering.id,
                        parent_id=folder.id,
                        kind="link",
                        title="Fictional reading list",
                        url="https://example.invalid/reading-list",
                    ),
                    OnlineSession(
                        tenant_id=tenant_id,
                        course_offering_id=introductory_offering.id,
                        title="Fictional online review",
                        starts_at=datetime.combine(today + timedelta(days=2), time(10), tzinfo=UTC),
                        url="https://example.invalid/online-review",
                    ),
                ]
            )
            assignments = {}
            for index, offering in enumerate(offerings[:4]):
                assignment = Assignment(
                    id=stable_id(slug, "assignment", f"{offering.id}:brief"),
                    tenant_id=tenant_id,
                    course_offering_id=offering.id,
                    created_by_faculty_id=staff[index % 3].id,
                    published_at=now - timedelta(days=31),
                    title=f"Fictional Course Brief {index + 1}",
                    description="Analyze a fictional case using course concepts.",
                    assignment_type=("assignment", "quiz", "project", "assignment")[index],
                    total_marks=20 + index * 5,
                    starts_at=datetime.combine(
                        today - timedelta(days=30 if index == 3 else 7),
                        time.min,
                        tzinfo=UTC,
                    ),
                    deadline_at=datetime.combine(
                        today + timedelta(days=14 + index * 7)
                        if index < 3
                        else today - timedelta(days=7),
                        time.min,
                        tzinfo=UTC,
                    ),
                    availability="Available to enrolled students",
                    brief_file_name="fictional-assignment-brief.pdf" if index == 0 else None,
                    brief_content=sample_pdf_bytes if index == 0 else None,
                )
                assignments[offering.id] = assignment
                session.add(assignment)
            session.flush()

            for index, offering in enumerate(offerings):
                schedules = (
                    ((index + 0) % 5, time(9, 0), time(10, 30)),
                    (((index + 2) % 5) + 2, time(11, 0), time(12, 30)),
                )
                if index % 3 == 0:
                    schedules = schedules + ((((index + 4) % 7), time(14, 0), time(15, 30)),)
                for session_index, (weekday, start_time, end_time) in enumerate(schedules):
                    session.add(
                        ClassSession(
                            id=stable_id(slug, "class_session", f"{offering.id}:{session_index}"),
                            tenant_id=tenant_id,
                            course_offering_id=offering.id,
                            weekday=weekday,
                            start_time=start_time,
                            end_time=end_time,
                            room=f"Demo Room {index + 1:02d}",
                        )
                    )
                mid_date = today + timedelta(days=21 + index)
                session.add(
                    Exam(
                        id=stable_id(slug, "exam", f"{offering.id}:mid_term"),
                        tenant_id=tenant_id,
                        course_offering_id=offering.id,
                        exam_type="mid_term",
                        exam_date=mid_date,
                        start_time=time(9, 0),
                        end_time=time(11, 0),
                        room=f"Exam Hall {index + 1:02d}",
                    )
                )
                if index < 6:
                    session.add(
                        Exam(
                            id=stable_id(slug, "exam", f"{offering.id}:final_term"),
                            tenant_id=tenant_id,
                            course_offering_id=offering.id,
                            exam_type="final_term",
                            exam_date=today + timedelta(days=70 + index),
                            start_time=time(13, 0),
                            end_time=time(15, 0),
                            room=f"Exam Hall {index + 1:02d}",
                        )
                    )

            for index, offering in enumerate(offerings[:3]):
                session.add(
                    MakeupClass(
                        id=stable_id(slug, "makeup", f"{offering.id}:{index}"),
                        tenant_id=tenant_id,
                        course_offering_id=offering.id,
                        class_date=today + timedelta(days=7 + index * 3),
                        start_time=time(15 + index, 0),
                        end_time=time(16 + index, 30),
                        room=f"Makeup Room {index + 1}",
                        reason="Fictional rescheduled class",
                        status="scheduled",
                    )
                )
            cancelled_offering = offerings[3]
            session.add(
                MakeupClass(
                    id=stable_id(slug, "makeup", f"{cancelled_offering.id}:cancelled"),
                    tenant_id=tenant_id,
                    course_offering_id=cancelled_offering.id,
                    class_date=today + timedelta(days=12),
                    start_time=time(16, 0),
                    end_time=time(17, 30),
                    room="Makeup Room 4",
                    reason="Fictional cancelled session",
                    status="cancelled",
                )
            )

            scale = [
                GradeScale(
                    tenant_id=tenant_id,
                    minimum_percentage=Decimal(minimum),
                    letter_grade=letter,
                    grade_points=Decimal(points),
                    failed=letter == "F",
                )
                for minimum, letter, points in (
                    (85, "A", 4),
                    (75, "B", 3),
                    (65, "C", 2),
                    (50, "D", 1),
                    (0, "F", 0),
                )
            ]
            historical_offering = CourseOffering(
                id=stable_id(slug, "offering", "historical"),
                tenant_id=tenant_id,
                course_id=courses[0].id,
                term_id=previous_term.id,
                section="A",
                instructor_name=staff[0].full_name,
            )
            assessment = Assessment(
                tenant_id=tenant_id,
                course_offering_id=offerings[0].id,
                name="Fictional midterm",
                published=True,
                category="Exam",
                total_marks=Decimal(40),
                weight=Decimal(40),
            )
            final = Assessment(
                tenant_id=tenant_id,
                course_offering_id=offerings[0].id,
                name="Fictional final",
                category="Exam",
                total_marks=60,
                weight=60,
            )
            session.add_all([*scale, historical_offering, assessment, final])
            examples = []
            for index, title in enumerate(
                ["Draft case study", "Review queue", "Awaiting release", "Published review"]
            ):
                example = Assignment(
                    id=stable_id(slug, "assignment", title),
                    tenant_id=tenant_id,
                    course_offering_id=offerings[3].id,
                    created_by_faculty_id=staff[0].id,
                    title=title,
                    total_marks=25,
                    availability="Available to enrolled students",
                    starts_at=now - timedelta(days=14),
                    deadline_at=now - timedelta(days=2) if index else now + timedelta(days=14),
                    status=("draft", "published", "published", "closed")[index],
                    published_at=now - timedelta(days=14) if index else None,
                )
                session.add(example)
                examples.append(example)
            session.flush()
            for index, section in enumerate(offerings):
                session.add(
                    Instructor(
                        tenant_id=tenant_id,
                        course_offering_id=section.id,
                        faculty_id=staff[index % 3].id,
                        role="primary",
                    )
                )
            session.add(
                Instructor(
                    tenant_id=tenant_id,
                    course_offering_id=offerings[0].id,
                    faculty_id=staff[2].id,
                    role="assistant",
                )
            )
            session.add(
                Instructor(
                    tenant_id=tenant_id,
                    course_offering_id=historical_offering.id,
                    faculty_id=staff[0].id,
                    role="primary",
                )
            )
            session.add_all(
                [
                    TenantModule(tenant_id=tenant_id, module="library"),
                    LibraryItem(
                        tenant_id=tenant_id,
                        title="Fictional Guide to Campus Research",
                        author="Demo Library Team",
                        category="Research",
                        isbn="9780000000019",
                        shelf_location="Demo A-12",
                    ),
                    OfficeContact(
                        tenant_id=tenant_id,
                        office_name="Fictional Registrar Office",
                        role="Student records",
                        email="registrar@example.invalid",
                        hours="Monday to Friday, 09:00 to 16:00",
                    ),
                ]
            )
            campus_event = CampusEvent(
                id=stable_id(slug, "event", "orientation"),
                tenant_id=tenant_id,
                title="Fictional campus orientation",
                description="An introduction to student resources.",
                venue="Demo Student Center",
                organiser="Fictional Student Services",
                starts_at=datetime.combine(today + timedelta(days=4), time(10), tzinfo=UTC),
                ends_at=datetime.combine(today + timedelta(days=4), time(11), tzinfo=UTC),
                status="published",
            )
            session.add(campus_event)
            session.add(
                Announcement(
                    id=stable_id(slug, "announcement", "orientation"),
                    tenant_id=tenant_id,
                    title="Fictional orientation notice",
                    body="Bring your fictional student ID to orientation.",
                    published_at=datetime.combine(today - timedelta(days=1), time(10), tzinfo=UTC),
                    pinned=True,
                )
            )
            rolls = demo_rolls(session, tenant, staff, offerings, now)
            audit_entries = []
            for student_index in range(10):
                registration = f"{short_code}-FIC-{student_index + 1:03d}"
                user = User(
                    id=stable_id(slug, "user", registration),
                    tenant_id=tenant_id,
                    username=registration,
                    password_hash=hasher.hash(demo_password),
                    role="student",
                    is_active=True,
                )
                session.add(user)
                session.flush()
                student = Student(
                    id=stable_id(slug, "student", registration),
                    tenant_id=tenant_id,
                    user_id=user.id,
                    registration_number=registration,
                    full_name=f"Fictional Student {short_code}{student_index + 1:02d}",
                    email=f"{registration.lower()}@example.invalid",
                    program_id=programs[student_index % 2].id,
                    current_term_id=current_term.id,
                    status="active",
                )
                session.add(student)
                session.flush()

                if student_index == 0:
                    ticket = HelpTicket(
                        id=stable_id(slug, "ticket", "welcome"),
                        tenant_id=tenant_id,
                        student_id=student.id,
                        category="Student records",
                        subject="Fictional enrollment question",
                        description="Where can I view my course enrollments?",
                        status="open",
                        created_at=datetime.combine(today - timedelta(days=1), time(9), tzinfo=UTC),
                    )
                    session.add(ticket)
                    session.flush()
                    session.add(
                        HelpMessage(
                            tenant_id=tenant_id,
                            ticket_id=ticket.id,
                            author_type="staff",
                            body="Open Enrolled Courses from your dashboard.",
                        )
                    )
                if student_index == 0:
                    session.add(
                        Notification(
                            id=stable_id(slug, "notification", "orientation"),
                            tenant_id=tenant_id,
                            student_id=student.id,
                            kind="event",
                            title="Orientation reminder",
                            message="Campus orientation starts next week.",
                            link=f"/events/{campus_event.id}",
                        )
                    )
                if student_index < 9:
                    for days_ago, description, debit, credit in (
                        (45, "Fictional tuition assessment", 3_000_000, 0),
                        (20, "Fictional scholarship credit", 0, 500_000 + student_index * 1_000),
                        (5, "Fictional campus services assessment", 25_000, 0),
                    ):
                        session.add(
                            LedgerEntry(
                                id=stable_id(slug, "ledger", f"{registration}:{days_ago}"),
                                tenant_id=tenant_id,
                                student_id=student.id,
                                entry_date=today - timedelta(days=days_ago),
                                description=description,
                                debit_minor=debit,
                                credit_minor=credit,
                            )
                        )
                historical_enrollment = Enrollment(
                    id=stable_id(slug, "enrollment", f"{registration}:historical"),
                    tenant_id=tenant_id,
                    student_id=student.id,
                    course_offering_id=historical_offering.id,
                    status="completed",
                    enrolled_at=datetime.combine(previous_term.start_date, time.min, tzinfo=UTC),
                )
                session.add(historical_enrollment)
                session.flush()
                historical_total = Decimal(88 - student_index * 5)
                band = next(item for item in scale if historical_total >= item.minimum_percentage)
                session.add(
                    CourseResult(
                        tenant_id=tenant_id,
                        enrollment_id=historical_enrollment.id,
                        total=historical_total,
                        letter_grade=band.letter_grade,
                        grade_points=band.grade_points,
                        failed=band.failed,
                        semester_number=1,
                        published=True,
                    )
                )
                enrollment_count = 5 + student_index % 2
                for course_index, offering in enumerate(offerings[:enrollment_count]):
                    enrollment_id = stable_id(slug, "enrollment", f"{registration}:{offering.id}")
                    enrollment = Enrollment(
                        id=enrollment_id,
                        tenant_id=tenant_id,
                        student_id=student.id,
                        course_offering_id=offering.id,
                        status="enrolled",
                        enrolled_at=datetime.combine(
                            today - timedelta(days=60), time.min, tzinfo=UTC
                        ),
                    )
                    session.add(enrollment)
                    session.flush()
                    if course_index == 0:
                        session.add(
                            AssessmentResult(
                                tenant_id=tenant_id,
                                course_offering_id=offering.id,
                                enrollment_id=enrollment_id,
                                assessment_id=assessment.id,
                                marks_obtained=Decimal(36 - student_index),
                                published=True,
                            )
                        )
                    if course_index == 0 and student_index < 3:
                        session.add(
                            AssessmentResult(
                                tenant_id=tenant_id,
                                course_offering_id=offering.id,
                                enrollment_id=enrollment_id,
                                assessment_id=final.id,
                                marks_obtained=48 - student_index,
                            )
                        )
                    if course_index == 3 and student_index in (1, 2):
                        for index, example in enumerate(examples[1:], 1):
                            graded = index > 1 or student_index == 1
                            session.add(
                                Submission(
                                    tenant_id=tenant_id,
                                    assignment_id=example.id,
                                    enrollment_id=enrollment_id,
                                    course_offering_id=offering.id,
                                    file_name="example.pdf",
                                    file_size=len(sample_pdf_bytes),
                                    file_content=sample_pdf_bytes,
                                    created_at=now - timedelta(days=4),
                                    status="graded" if graded else "submitted",
                                    graded_by_faculty_id=staff[0].id if graded else None,
                                    graded_at=now - timedelta(days=1) if graded else None,
                                    marks_obtained=21 if graded else None,
                                    grade_published=index == 3,
                                    feedback="Clear explanation." if graded else None,
                                )
                            )
                    if student_index == 0 and course_index in (1, 2):
                        assignment = assignments[offering.id]
                        session.add(
                            Submission(
                                id=stable_id(slug, "submission", f"{registration}:{assignment.id}"),
                                tenant_id=tenant_id,
                                assignment_id=assignment.id,
                                enrollment_id=enrollment_id,
                                course_offering_id=offering.id,
                                file_name="fictional-course-brief.pdf",
                                file_size=len(sample_pdf_bytes),
                                file_content=sample_pdf_bytes,
                                grade_published=course_index == 2,
                                status="submitted" if course_index == 1 else "graded",
                            )
                        )

                    for attendance_index in range(20):
                        below_minimum = student_index < 2 and course_index == 0
                        absent_count = 7 if below_minimum else 2
                        status = "absent" if attendance_index < absent_count else "present"
                        day = today - timedelta(days=attendance_index + 1)
                        record = AttendanceRecord(
                            id=stable_id(
                                slug,
                                "attendance",
                                f"{registration}:{offering.id}:{attendance_index}",
                            ),
                            tenant_id=tenant_id,
                            enrollment_id=enrollment_id,
                            class_date=day,
                            status=status,
                        )
                        if (offering.id, day) in rolls:
                            roll, actor, stamp = rolls[offering.id, day]
                            record.attendance_session_id = roll.id
                            record.course_offering_id = offering.id
                            record.marked_at = stamp
                            record.marked_by = str(actor) if actor else "system"
                            record.source = "faculty" if actor else "auto_absent"
                            audit_entries.append(
                                AttendanceAudit(
                                    tenant_id=tenant_id,
                                    attendance_session_id=roll.id,
                                    attendance_record_id=record.id,
                                    user_id=actor,
                                    action="submit" if actor else "auto_absent",
                                    new_status=status,
                                    changed_at=stamp,
                                )
                            )
                        session.add(record)
            session.flush()
            session.add_all(audit_entries)


def demo_rolls(db, tenant, staff, offerings, now):
    # Link only genuine dated examples. Other legacy dates retain their original totals.
    today = now.date()
    rolls = {}
    for index, offering in enumerate(offerings):
        instructor = staff[index % 3]
        weekday = index % 5
        day = today - timedelta(days=7 + (today.weekday() - weekday) % 7)
        stamp = datetime.combine(day, time(10, 30), UTC)
        roll = AttendanceSession(
            id=stable_id(tenant.slug, "roll", str(index)),
            tenant_id=tenant.id,
            course_offering_id=offering.id,
            class_date=day,
            start_time=time(9),
            end_time=time(10, 30),
            kind="regular",
            source_id=stable_id(tenant.slug, "class_session", f"{offering.id}:0"),
            status="locked",
            submitted_by_faculty_id=instructor.id,
            submitted_at=stamp,
            locked_at=stamp + timedelta(days=1),
            edit_until=stamp + timedelta(days=1),
            version=1,
        )
        db.add(roll)
        rolls[offering.id, day] = roll, instructor.user_id, stamp
    db.flush()
    for roll, actor, stamp in rolls.values():
        db.add(
            AttendanceAudit(
                tenant_id=tenant.id,
                attendance_session_id=roll.id,
                changed_at=roll.locked_at,
                action="lock",
            )
        )
    for index, offset, state in [
        (0, 2, "auto_absent"),
        (1, 1, "submitted"),
        (0, 0, "open"),
        (1, 0, "open"),
    ]:
        date_of_class = today - timedelta(days=offset)
        offering = offerings[index]
        source = MakeupClass(
            id=stable_id(tenant.slug, "roll_source", f"{index}:{offset}"),
            tenant_id=tenant.id,
            course_offering_id=offering.id,
            class_date=date_of_class,
            start_time=time.min,
            end_time=time(0, 30),
            room=offering.room,
            reason="Fictional attendance practice",
            status="scheduled" if not offset else "held",
        )
        db.add(source)
        db.flush()
        submitted = state == "submitted"
        stamp = (
            now if not submitted else datetime.combine(today, time.min, UTC) - timedelta(seconds=1)
        )
        roll = AttendanceSession(
            id=stable_id(tenant.slug, "roll", f"{index}:{offset}"),
            tenant_id=tenant.id,
            course_offering_id=offering.id,
            class_date=date_of_class,
            start_time=source.start_time,
            end_time=source.end_time,
            kind="makeup",
            source_id=source.id,
            status=state,
            submitted_by_faculty_id=staff[index].id if submitted else None,
            submitted_at=stamp if submitted else None,
            version=int(bool(offset)),
            edit_until=stamp + timedelta(days=1) if offset else None,
        )
        db.add(roll)
        if offset:
            rolls[offering.id, date_of_class] = (
                roll,
                staff[index].user_id if submitted else None,
                stamp,
            )
    db.flush()
    return rolls


def main() -> None:
    engine = create_engine(settings.database_url)
    seed_demo_data(engine, settings.demo_password)
    engine.dispose()
    print("Demo data rebuilt for demo-a and demo-b.")


if __name__ == "__main__":
    main()
