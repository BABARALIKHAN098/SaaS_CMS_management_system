from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment, Term
from app.assignments.models import Assignment, Submission
from app.tenants.models import Tenant


class AssignmentRepository:
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        self.session = session
        self.tenant_id = tenant_id

    def _student_assignments(self, student_id: UUID, now):
        statement = (
            select(Assignment, Course, CourseOffering, Enrollment, Submission, Tenant.timezone)
            .join(
                CourseOffering,
                (CourseOffering.tenant_id == Assignment.tenant_id)
                & (CourseOffering.id == Assignment.course_offering_id),
            )
            .join(
                Course,
                (Course.tenant_id == CourseOffering.tenant_id)
                & (Course.id == CourseOffering.course_id),
            )
            .join(
                Term,
                (Term.tenant_id == CourseOffering.tenant_id) & (Term.id == CourseOffering.term_id),
            )
            .join(
                Enrollment,
                (Enrollment.tenant_id == Assignment.tenant_id)
                & (Enrollment.course_offering_id == Assignment.course_offering_id)
                & (Enrollment.student_id == student_id)
                & (Enrollment.status == "enrolled"),
            )
            .outerjoin(
                Submission,
                (Submission.tenant_id == Assignment.tenant_id)
                & (Submission.assignment_id == Assignment.id)
                & (Submission.enrollment_id == Enrollment.id),
            )
            .join(Tenant, Tenant.id == Assignment.tenant_id)
            .where(
                Assignment.tenant_id == self.tenant_id,
                Term.is_current.is_(True),
                Assignment.status != "draft",
                Assignment.starts_at <= (now or datetime.now(UTC)),
            )
        )
        return statement

    def list_for_student(
        self,
        student_id: UUID,
        *,
        assignment_id: UUID | None = None,
        status: str | None = None,
        course: str | None = None,
        now=None,
        offset: int = 0,
        limit: int | None = None,
    ):
        statement = self._student_assignments(student_id, now)
        if assignment_id is not None:
            statement = statement.where(Assignment.id == assignment_id)
        if status == "submitted":
            statement = statement.where(Submission.status == "submitted")
        elif status == "graded":
            statement = statement.where(Submission.status == "graded")
        elif status == "expired":
            statement = statement.where(Submission.id.is_(None), Assignment.deadline_at <= now)
        elif status == "pending":
            statement = statement.where(Submission.id.is_(None), Assignment.deadline_at > now)
        if course:
            statement = statement.where(Course.code.ilike(f"%{course}%"))
        statement = statement.order_by(Assignment.deadline_at, Course.code, Assignment.title)
        if limit is not None:
            statement = statement.offset(offset).limit(limit)
        return self.session.execute(statement).all()

    def count_for_student(
        self,
        student_id: UUID,
        *,
        status: str | None = None,
        course: str | None = None,
        now=None,
    ) -> int:
        statement = self._student_assignments(student_id, now)
        if status == "submitted":
            statement = statement.where(Submission.status == "submitted")
        elif status == "graded":
            statement = statement.where(Submission.status == "graded")
        elif status == "expired":
            statement = statement.where(Submission.id.is_(None), Assignment.deadline_at <= now)
        elif status == "pending":
            statement = statement.where(Submission.id.is_(None), Assignment.deadline_at > now)
        if course:
            statement = statement.where(Course.code.ilike(f"%{course}%"))
        count_statement = statement.with_only_columns(func.count(Assignment.id)).order_by(None)
        return self.session.scalar(count_statement) or 0

    def get_for_student(self, student_id: UUID, assignment_id: UUID, now=None) -> Assignment | None:
        return self.session.scalar(
            select(Assignment)
            .join(
                Enrollment,
                (Enrollment.tenant_id == Assignment.tenant_id)
                & (Enrollment.course_offering_id == Assignment.course_offering_id)
                & (Enrollment.student_id == student_id)
                & (Enrollment.status == "enrolled"),
            )
            .join(
                CourseOffering,
                (CourseOffering.tenant_id == Assignment.tenant_id)
                & (CourseOffering.id == Assignment.course_offering_id),
            )
            .join(
                Term,
                (Term.tenant_id == CourseOffering.tenant_id)
                & (Term.id == CourseOffering.term_id)
                & (Term.is_current.is_(True)),
            )
            .where(
                Assignment.tenant_id == self.tenant_id,
                Assignment.id == assignment_id,
                Assignment.status != "draft",
                Assignment.starts_at <= (now or datetime.now(UTC)),
            )
        )

    def submission_context(self, student_id: UUID, assignment_id: UUID):
        return self.session.execute(
            select(Assignment, Enrollment, Submission, Tenant.submission_upload_limit_mb)
            .join(
                Enrollment,
                (Enrollment.tenant_id == Assignment.tenant_id)
                & (Enrollment.course_offering_id == Assignment.course_offering_id)
                & (Enrollment.student_id == student_id)
                & (Enrollment.status == "enrolled"),
            )
            .join(
                CourseOffering,
                (CourseOffering.tenant_id == Assignment.tenant_id)
                & (CourseOffering.id == Assignment.course_offering_id),
            )
            .join(
                Term,
                (Term.tenant_id == CourseOffering.tenant_id)
                & (Term.id == CourseOffering.term_id)
                & (Term.is_current.is_(True)),
            )
            .join(Tenant, Tenant.id == Assignment.tenant_id)
            .outerjoin(
                Submission,
                (Submission.tenant_id == Assignment.tenant_id)
                & (Submission.assignment_id == Assignment.id)
                & (Submission.enrollment_id == Enrollment.id),
            )
            .where(
                Assignment.tenant_id == self.tenant_id,
                Assignment.id == assignment_id,
                Assignment.status != "draft",
            )
        ).first()
