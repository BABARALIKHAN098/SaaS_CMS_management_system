from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment, Term
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, Exam, MakeupClass


class TimetableRepository:
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        self.session = session
        self.tenant_id = tenant_id

    def tenant_timezone(self) -> str:
        return (
            self.session.scalar(select(Tenant.timezone).where(Tenant.id == self.tenant_id)) or "UTC"
        )

    def current_term(self) -> Term | None:
        return self.session.scalar(
            select(Term).where(
                Term.tenant_id == self.tenant_id,
                Term.is_current.is_(True),
            )
        )

    def weekly_sessions(self, student_id: UUID, term_id: UUID):
        return self.session.execute(
            select(
                ClassSession,
                Course,
                CourseOffering,
            )
            .join(
                CourseOffering,
                (CourseOffering.id == ClassSession.course_offering_id)
                & (CourseOffering.tenant_id == ClassSession.tenant_id),
            )
            .join(
                Enrollment,
                (Enrollment.course_offering_id == CourseOffering.id)
                & (Enrollment.tenant_id == CourseOffering.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                ClassSession.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
            .order_by(ClassSession.weekday, ClassSession.start_time)
        ).all()

    def regular_and_makeup(self, student_id: UUID, term_id: UUID, weekday: int, class_date: date):
        regular = self.session.execute(
            select(ClassSession, Course, CourseOffering)
            .join(
                CourseOffering,
                (CourseOffering.id == ClassSession.course_offering_id)
                & (CourseOffering.tenant_id == ClassSession.tenant_id),
            )
            .join(
                Enrollment,
                (Enrollment.course_offering_id == CourseOffering.id)
                & (Enrollment.tenant_id == CourseOffering.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                ClassSession.tenant_id == self.tenant_id,
                ClassSession.weekday == weekday,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
            .order_by(ClassSession.start_time)
        ).all()
        makeup = self.session.execute(
            select(MakeupClass, Course, CourseOffering)
            .join(
                CourseOffering,
                (CourseOffering.id == MakeupClass.course_offering_id)
                & (CourseOffering.tenant_id == MakeupClass.tenant_id),
            )
            .join(
                Enrollment,
                (Enrollment.course_offering_id == CourseOffering.id)
                & (Enrollment.tenant_id == CourseOffering.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                MakeupClass.tenant_id == self.tenant_id,
                MakeupClass.class_date == class_date,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
            .order_by(MakeupClass.start_time)
        ).all()
        return regular, makeup

    def count_makeup(self, student_id: UUID, term_id: UUID, from_date: date) -> int:
        return (
            self.session.scalar(
                select(func.count(MakeupClass.id))
                .join(
                    CourseOffering,
                    (CourseOffering.id == MakeupClass.course_offering_id)
                    & (CourseOffering.tenant_id == MakeupClass.tenant_id),
                )
                .join(
                    Enrollment,
                    (Enrollment.course_offering_id == CourseOffering.id)
                    & (Enrollment.tenant_id == CourseOffering.tenant_id),
                )
                .where(
                    MakeupClass.tenant_id == self.tenant_id,
                    MakeupClass.status == "scheduled",
                    MakeupClass.class_date >= from_date,
                    Enrollment.student_id == student_id,
                    Enrollment.status == "enrolled",
                    CourseOffering.term_id == term_id,
                )
            )
            or 0
        )

    def makeup(self, student_id: UUID, term_id: UUID, from_date: date, offset: int, limit: int):
        return self.session.execute(
            select(MakeupClass, Course, CourseOffering)
            .join(
                CourseOffering,
                (CourseOffering.id == MakeupClass.course_offering_id)
                & (CourseOffering.tenant_id == MakeupClass.tenant_id),
            )
            .join(
                Enrollment,
                (Enrollment.course_offering_id == CourseOffering.id)
                & (Enrollment.tenant_id == CourseOffering.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                MakeupClass.tenant_id == self.tenant_id,
                MakeupClass.status == "scheduled",
                MakeupClass.class_date >= from_date,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
            .order_by(MakeupClass.class_date, MakeupClass.start_time)
            .offset(offset)
            .limit(limit)
        ).all()

    def exams(self, student_id: UUID, term_id: UUID, exam_type: str | None):
        statement = (
            select(Exam, Course)
            .join(
                CourseOffering,
                (CourseOffering.id == Exam.course_offering_id)
                & (CourseOffering.tenant_id == Exam.tenant_id),
            )
            .join(
                Enrollment,
                (Enrollment.course_offering_id == CourseOffering.id)
                & (Enrollment.tenant_id == CourseOffering.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                Exam.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
        )
        if exam_type is not None:
            statement = statement.where(Exam.exam_type == exam_type)
        return self.session.execute(statement.order_by(Exam.exam_date, Exam.start_time)).all()
