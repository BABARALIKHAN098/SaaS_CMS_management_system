from datetime import date
from uuid import UUID

from sqlalchemy import and_, case, func, select

from app.academics.models import Course, CourseOffering, Enrollment, Student, Term
from app.core.repository import BaseRepository
from app.grades.models import Assessment, AssessmentResult, CourseResult
from app.tenants.models import Tenant


class GradeRepository(BaseRepository[Enrollment]):
    def __init__(self, session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Enrollment)

    def _courses(self, student_id: UUID):
        return (
            select(Enrollment, Course, Term, CourseResult)
            .join(
                CourseOffering,
                and_(
                    CourseOffering.id == Enrollment.course_offering_id,
                    CourseOffering.tenant_id == Enrollment.tenant_id,
                ),
            )
            .join(
                Course,
                and_(Course.id == CourseOffering.course_id, Course.tenant_id == self.tenant_id),
            )
            .join(
                Term,
                and_(Term.id == CourseOffering.term_id, Term.tenant_id == self.tenant_id),
            )
            .outerjoin(
                CourseResult,
                and_(
                    CourseResult.enrollment_id == Enrollment.id,
                    CourseResult.tenant_id == self.tenant_id,
                    CourseResult.published.is_(True),
                ),
            )
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.status != "dropped",
            )
        )

    def current_courses(self, student_id: UUID):
        statement = self._courses(student_id).where(Term.is_current.is_(True))
        return self.session.execute(statement.order_by(Course.code, Enrollment.id)).all()

    def detail(self, student_id: UUID, enrollment_id: UUID):
        return self.session.execute(
            self._courses(student_id).where(Enrollment.id == enrollment_id)
        ).one_or_none()

    def assessments(self, enrollment: Enrollment):
        return self.session.execute(
            select(Assessment, AssessmentResult)
            .join(
                AssessmentResult,
                and_(
                    AssessmentResult.assessment_id == Assessment.id,
                    AssessmentResult.tenant_id == Assessment.tenant_id,
                    AssessmentResult.course_offering_id == Assessment.course_offering_id,
                ),
            )
            .where(
                Assessment.tenant_id == self.tenant_id,
                Assessment.course_offering_id == enrollment.course_offering_id,
                AssessmentResult.enrollment_id == enrollment.id,
                AssessmentResult.published.is_(True),
            )
            .order_by(Assessment.name, Assessment.id)
        ).all()

    def historical_courses(self, student_id: UUID, today: date):
        statement = self._courses(student_id).where(
            Term.is_current.is_(False), Term.end_date < today
        )
        return self.session.execute(
            statement.order_by(Term.end_date.desc(), Term.id, Course.code)
        ).all()

    def compare_classmates(self, student_id: UUID, term_id: UUID, today: date):
        cohort = (
            select(Enrollment.student_id.label("student_id"))
            .join(CourseOffering, CourseOffering.id == Enrollment.course_offering_id)
            .join(Student, Student.id == Enrollment.student_id)
            .where(
                Enrollment.tenant_id == self.tenant_id,
                CourseOffering.tenant_id == self.tenant_id,
                Student.tenant_id == self.tenant_id,
                CourseOffering.term_id == term_id,
                Enrollment.status != "dropped",
                Student.program_id
                == select(Student.program_id)
                .where(Student.tenant_id == self.tenant_id, Student.id == student_id)
                .scalar_subquery(),
            )
            .distinct()
            .cte()
        )
        scores = (
            select(
                Enrollment.student_id.label("student_id"),
                func.sum(CourseResult.grade_points * Course.credit_hours).label("points"),
                func.sum(Course.credit_hours).label("credits"),
            )
            .select_from(Enrollment)
            .join(cohort, cohort.c.student_id == Enrollment.student_id)
            .join(CourseResult, CourseResult.enrollment_id == Enrollment.id)
            .join(CourseOffering, CourseOffering.id == Enrollment.course_offering_id)
            .join(Course, Course.id == CourseOffering.course_id)
            .join(Term, Term.id == CourseOffering.term_id)
            .where(
                Enrollment.tenant_id == self.tenant_id,
                CourseResult.tenant_id == self.tenant_id,
                CourseOffering.tenant_id == self.tenant_id,
                Course.tenant_id == self.tenant_id,
                Term.tenant_id == self.tenant_id,
                Enrollment.status != "dropped",
                CourseResult.published.is_(True),
                Term.is_current.is_(False),
                Term.end_date < today,
                Course.credit_hours > 0,
            )
            .group_by(Enrollment.student_id)
            .cte()
        )
        own = select(scores).where(scores.c.student_id == student_id).cte()
        peer_side = scores.c.points * own.c.credits
        own_side = own.c.points * scores.c.credits
        minimum = (
            select(Tenant.grade_comparison_minimum)
            .where(Tenant.id == self.tenant_id)
            .scalar_subquery()
        )
        return self.session.execute(
            select(
                func.max(scores.c.points / scores.c.credits),
                own.c.points / own.c.credits,
                func.sum(case((peer_side > own_side, 1), else_=0)),
                func.sum(case((peer_side < own_side, 1), else_=0)),
            )
            .select_from(scores.join(own, scores.c.credits > 0))
            .group_by(own.c.points, own.c.credits)
            .having(func.count() >= case((minimum < 2, 2), else_=minimum))
        ).one_or_none()
