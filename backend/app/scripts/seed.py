from datetime import UTC, date, datetime, time, timedelta
from io import BytesIO
from uuid import NAMESPACE_URL, UUID, uuid5

from argon2 import PasswordHasher
from pypdf import PdfWriter
from sqlalchemy import create_engine, delete
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment, Program, Student, Term
from app.assignments.models import Assignment, Submission
from app.attendance.models import AttendanceRecord
from app.auth.models import AuditLog, RefreshToken, User
from app.core.config import settings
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
    today = date.today()
    hasher = PasswordHasher()
    pdf_writer = PdfWriter()
    pdf_writer.add_blank_page(width=72, height=72)
    sample_pdf = BytesIO()
    pdf_writer.write(sample_pdf)
    sample_pdf_bytes = sample_pdf.getvalue()
    with Session(engine) as session, session.begin():
        for model in (
            Submission,
            Assignment,
            Exam,
            MakeupClass,
            ClassSession,
            Exam,
            MakeupClass,
            ClassSession,
            AttendanceRecord,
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
            session.execute(delete(model))

        for slug, tenant_name, color, short_code in TENANTS:
            tenant_id = stable_id(slug, "tenant", slug)
            tenant = Tenant(
                id=tenant_id,
                name=tenant_name,
                slug=slug,
                primary_color=color,
                attendance_minimum_percent=75,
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

            offerings = []
            for index, course in enumerate(courses):
                offering = CourseOffering(
                    id=stable_id(slug, "offering", course.code),
                    tenant_id=tenant_id,
                    course_id=course.id,
                    term_id=current_term.id,
                    section="A",
                    instructor_name=f"Fictional Instructor {index + 1:02d}",
                    room=f"Demo Room {index + 1:02d}",
                    schedule_note="Fictional schedule",
                )
                offerings.append(offering)
                session.add(offering)
            session.flush()

            assignments = {}
            for index, offering in enumerate(offerings[:4]):
                assignment = Assignment(
                    id=stable_id(slug, "assignment", f"{offering.id}:brief"),
                    tenant_id=tenant_id,
                    course_offering_id=offering.id,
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
                    if student_index == 0 and course_index in (1, 2):
                        assignment = assignments[offering.id]
                        session.add(
                            Submission(
                                id=stable_id(
                                    slug, "submission", f"{registration}:{assignment.id}"
                                ),
                                tenant_id=tenant_id,
                                assignment_id=assignment.id,
                                enrollment_id=enrollment_id,
                                course_offering_id=offering.id,
                                file_name="fictional-course-brief.pdf",
                                file_size=len(sample_pdf_bytes),
                                file_content=sample_pdf_bytes,
                                status="submitted" if course_index == 1 else "graded",
                            )
                        )

                    for attendance_index in range(20):
                        below_minimum = student_index < 2 and course_index == 0
                        absent_count = 7 if below_minimum else 2
                        status = "absent" if attendance_index < absent_count else "present"
                        session.add(
                            AttendanceRecord(
                                id=stable_id(
                                    slug,
                                    "attendance",
                                    f"{registration}:{offering.id}:{attendance_index}",
                                ),
                                tenant_id=tenant_id,
                                enrollment_id=enrollment_id,
                                class_date=today - timedelta(days=attendance_index + 1),
                                status=status,
                            )
                        )


def main() -> None:
    engine = create_engine(settings.database_url)
    seed_demo_data(engine, settings.demo_password)
    engine.dispose()
    print("Demo data rebuilt for demo-a and demo-b.")


if __name__ == "__main__":
    main()
