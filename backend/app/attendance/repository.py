from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment
from app.attendance.models import AttendanceRecord
from app.core.repository import BaseRepository


class AttendanceRepository(BaseRepository[AttendanceRecord]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, AttendanceRecord)

    def summary_for_student(
        self,
        student_id: UUID,
        term_id: UUID,
        course_offering_id: UUID | None = None,
        *,
        offset: int = 0,
        limit: int = 100,
    ):
        statement = (
            select(
                Enrollment.id.label("enrollment_id"),
                CourseOffering.id.label("course_offering_id"),
                Course.id.label("course_id"),
                Course.code.label("course_code"),
                Course.title.label("course_title"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "present", 1), else_=0)), 0
                ).label("present"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "late", 1), else_=0)), 0
                ).label("late"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)), 0
                ).label("absent"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "leave", 1), else_=0)), 0
                ).label("leave"),
            )
            .join(
                CourseOffering,
                (CourseOffering.id == Enrollment.course_offering_id)
                & (CourseOffering.tenant_id == Enrollment.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .outerjoin(
                AttendanceRecord,
                (AttendanceRecord.enrollment_id == Enrollment.id)
                & (AttendanceRecord.tenant_id == Enrollment.tenant_id),
            )
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
            .group_by(
                Enrollment.id,
                CourseOffering.id,
                Course.id,
                Course.code,
                Course.title,
            )
            .order_by(Course.code, CourseOffering.section)
        )
        if course_offering_id is not None:
            statement = statement.where(CourseOffering.id == course_offering_id)
        statement = statement.offset(offset).limit(limit)
        return self.session.execute(statement).all()

    def count_student_summaries(
        self,
        student_id: UUID,
        term_id: UUID,
        course_offering_id: UUID | None = None,
    ) -> int:
        statement = (
            select(func.count(Enrollment.id))
            .join(
                CourseOffering,
                (CourseOffering.id == Enrollment.course_offering_id)
                & (CourseOffering.tenant_id == Enrollment.tenant_id),
            )
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
        )
        if course_offering_id is not None:
            statement = statement.where(CourseOffering.id == course_offering_id)
        return self.session.scalar(statement) or 0

    def records_for_enrollment(
        self,
        enrollment_id: UUID,
        *,
        from_date,
        to_date,
        offset: int,
        limit: int,
    ):
        statement = select(AttendanceRecord).where(
            AttendanceRecord.tenant_id == self.tenant_id,
            AttendanceRecord.enrollment_id == enrollment_id,
        )
        if from_date is not None:
            statement = statement.where(AttendanceRecord.class_date >= from_date)
        if to_date is not None:
            statement = statement.where(AttendanceRecord.class_date <= to_date)
        return self.session.scalars(
            statement.order_by(AttendanceRecord.class_date.desc(), AttendanceRecord.id)
            .offset(offset)
            .limit(limit)
        ).all()

    def count_records_for_enrollment(
        self,
        enrollment_id: UUID,
        *,
        from_date,
        to_date,
    ) -> int:
        statement = select(func.count(AttendanceRecord.id)).where(
            AttendanceRecord.tenant_id == self.tenant_id,
            AttendanceRecord.enrollment_id == enrollment_id,
        )
        if from_date is not None:
            statement = statement.where(AttendanceRecord.class_date >= from_date)
        if to_date is not None:
            statement = statement.where(AttendanceRecord.class_date <= to_date)
        return self.session.scalar(statement) or 0

    def dashboard_course_totals(self, student_id: UUID, term_id: UUID):
        statement = (
            select(
                Enrollment.id.label("enrollment_id"),
                Course.id.label("course_id"),
                Course.code.label("course_code"),
                Course.title.label("course_title"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "present", 1), else_=0)), 0
                ).label("present"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "late", 1), else_=0)), 0
                ).label("late"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)), 0
                ).label("absent"),
                func.coalesce(
                    func.sum(case((AttendanceRecord.status == "leave", 1), else_=0)), 0
                ).label("leave"),
                func.count(func.distinct(Enrollment.id)).label("enrollment_count"),
            )
            .join(
                CourseOffering,
                (CourseOffering.id == Enrollment.course_offering_id)
                & (CourseOffering.tenant_id == Enrollment.tenant_id),
            )
            .join(
                Course,
                (Course.id == CourseOffering.course_id)
                & (Course.tenant_id == CourseOffering.tenant_id),
            )
            .outerjoin(
                AttendanceRecord,
                (AttendanceRecord.enrollment_id == Enrollment.id)
                & (AttendanceRecord.tenant_id == Enrollment.tenant_id),
            )
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.status == "enrolled",
                CourseOffering.term_id == term_id,
            )
            .group_by(Enrollment.id, Course.id, Course.code, Course.title)
            .order_by(Course.code)
        )
        return self.session.execute(statement).all()
