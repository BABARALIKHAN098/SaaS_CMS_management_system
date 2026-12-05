from uuid import UUID

from sqlalchemy import func, select, true
from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment, Program, Student, Term
from app.core.repository import BaseRepository
from app.tenants.models import Tenant


class ProgramRepository(BaseRepository[Program]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Program)


class TermRepository(BaseRepository[Term]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Term)

    def get_current(self) -> Term | None:
        return self.session.scalar(
            select(Term).where(Term.tenant_id == self.tenant_id, Term.is_current.is_(True))
        )


class CourseRepository(BaseRepository[Course]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Course)


class CourseOfferingRepository(BaseRepository[CourseOffering]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, CourseOffering)


class EnrollmentRepository(BaseRepository[Enrollment]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Enrollment)

    def list_for_student(
        self,
        student_id: UUID,
        *,
        status: str | None,
        term_id: UUID | None,
        offset: int,
        limit: int,
    ):
        statement = (
            select(Enrollment, Course, CourseOffering, Term)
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
            .join(
                Term,
                (Term.id == CourseOffering.term_id)
                & (Term.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
            )
        )
        if status is not None:
            statement = statement.where(Enrollment.status == status)
        if term_id is not None:
            statement = statement.where(CourseOffering.term_id == term_id)
        return self.session.execute(
            statement.order_by(Course.code, CourseOffering.section, Enrollment.id)
            .offset(offset)
            .limit(limit)
        ).all()

    def count_for_student(
        self, student_id: UUID, *, status: str | None, term_id: UUID | None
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
            )
        )
        if status is not None:
            statement = statement.where(Enrollment.status == status)
        if term_id is not None:
            statement = statement.where(CourseOffering.term_id == term_id)
        return self.session.scalar(statement) or 0

    def get_student_detail(self, student_id: UUID, enrollment_id: UUID):
        return self.session.execute(
            select(Enrollment, Course, CourseOffering, Term)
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
            .join(
                Term,
                (Term.id == CourseOffering.term_id)
                & (Term.tenant_id == CourseOffering.tenant_id),
            )
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.id == enrollment_id,
            )
        ).first()

    def get_owned(self, student_id: UUID, enrollment_id: UUID) -> Enrollment | None:
        return self.session.scalar(
            select(Enrollment).where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.id == enrollment_id,
            )
        )


class StudentRepository(BaseRepository[Student]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Student)

    def get_profile(self, student_id: UUID):
        return self.session.execute(
            select(Student, Program, Term, Tenant.timezone)
            .join(
                Program,
                (Program.id == Student.program_id) & (Program.tenant_id == Student.tenant_id),
            )
            .join(
                Term,
                (Term.id == Student.current_term_id) & (Term.tenant_id == Student.tenant_id),
            )
            .join(Tenant, Tenant.id == Student.tenant_id)
            .where(Student.tenant_id == self.tenant_id, Student.id == student_id)
        ).first()

    def get_dashboard_profile(self, student_id: UUID):
        current_term = (
            select(Term.id, Term.name)
            .where(Term.tenant_id == self.tenant_id, Term.is_current.is_(True))
            .subquery()
        )
        return self.session.execute(
            select(
                Student,
                Program.name,
                current_term.c.id,
                current_term.c.name,
                Tenant.attendance_minimum_percent,
            )
            .join(
                Program,
                (Program.id == Student.program_id) & (Program.tenant_id == Student.tenant_id),
            )
            .join(Tenant, Tenant.id == Student.tenant_id)
            .outerjoin(current_term, true())
            .where(Student.tenant_id == self.tenant_id, Student.id == student_id)
        ).first()


class TenantRepository(BaseRepository[Tenant]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Tenant)

    def get_public_theme(self) -> Tenant | None:
        return self.session.scalar(select(Tenant).where(Tenant.id == self.tenant_id))

    def get_attendance_minimum_percent(self) -> int:
        return self.session.scalar(
            select(Tenant.attendance_minimum_percent).where(Tenant.id == self.tenant_id)
        )
