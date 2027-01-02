from datetime import UTC
from uuid import uuid4

from fastapi import Depends, HTTPException, Request
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, aliased, defer

from app.academics.models import Course, CourseOffering, Enrollment, Student, Term
from app.assignments.clock import Clock, get_clock
from app.assignments.models import Assignment, GradingAudit, Submission
from app.core.database import get_db
from app.faculty.repository import FacultyRepository
from app.faculty.router import Context
from app.grades.models import Assessment, AssessmentResult, CourseResult, GradeScale
from app.tenants.models import Tenant


def require(condition, detail="not_found", status=404):
    if not condition:
        raise HTTPException(status, detail)


def utc(t):
    return t.astimezone(UTC) if t.tzinfo else t.replace(tzinfo=UTC)


class GradingRepository(FacultyRepository):
    def __init__(
        self,
        request: Request,
        context: Context,
        db: Session = Depends(get_db),
        clock: Clock = Depends(get_clock),
    ):
        super().__init__(db, context.tenant_id)
        self.actor = context.faculty_id
        self.ip = request.client.host if request.client else None
        self.clock = clock
        self.write = request.method != "GET"
        self.readonly = self.active_profile(context.user_id).status != "active"
        require(not self.write or not self.readonly, "read_only", 403)

    def scoped(self, model):
        return select(model).where(model.tenant_id == self.tenant_id)

    def owned(self, model):
        field = CourseOffering.id if model is CourseOffering else model.course_offering_id
        return self.scoped(model).where(field.in_(self.assigned(self.actor)))

    def course(self, oid):
        q = self.owned(CourseOffering).where(CourseOffering.id == oid)
        obj = self.session.scalar(q.with_for_update() if self.write else q)
        require(obj)
        return obj

    def target(self, model, key):
        q = self.owned(model).where(model.id == key)
        if self.write:
            oid = self.session.scalar(q.with_only_columns(model.course_offering_id))
            require(oid)
            self.course(oid)
            q = q.with_for_update()
        obj = self.session.scalar(q)
        require(obj)
        return obj

    def roster(self, oid):
        q = (
            self.scoped(Enrollment)
            .join(Student, Student.id == Enrollment.student_id)
            .where(
                Enrollment.course_offering_id == oid,
                Enrollment.status == "enrolled",
                Student.tenant_id == self.tenant_id,
            )
            .with_only_columns(Enrollment.id, Student.full_name, Student.registration_number)
        )
        return {
            eid: dict(enrollment_id=eid, name=name, registration_number=reg)
            for eid, name, reg in self.session.execute(q.order_by(Student.registration_number))
        }

    def submissions(self, a):
        q = (
            self.scoped(Submission)
            .where(Submission.assignment_id == a.id)
            .options(defer(Submission.file_content))
        )
        return {s.id: s for s in self.session.scalars(q)}

    def exams(self, oid):
        return self.session.scalars(
            self.scoped(Assessment)
            .where(Assessment.course_offering_id == oid)
            .order_by(Assessment.name)
        ).all()

    def results(self, exam):
        return {
            r.enrollment_id: r
            for r in self.session.scalars(
                self.scoped(AssessmentResult).where(AssessmentResult.assessment_id == exam.id)
            )
        }

    def linked(self, exam):
        return self.session.scalar(
            self.scoped(Assignment).where(Assignment.assessment_id == exam.id)
        )

    def audit(self, action, obj, old=None, new=None, reason=None):
        self.session.add(
            GradingAudit(
                tenant_id=self.tenant_id,
                faculty_id=self.actor,
                action=action,
                target_type=obj.__tablename__,
                target_id=obj.id,
                previous_marks=old,
                new_marks=new,
                reason=reason,
                ip_address=self.ip,
            )
        )

    def write_submission_batch(self, assignment, rows, now):
        # One typed update avoids a database round trip per submission.
        self.session.execute(
            text("""
            UPDATE submissions AS s SET marks_obtained=v.mark, feedback=v.feedback,
                graded_at=:stamp, updated_at=:stamp, graded_by_faculty_id=:actor, status='graded'
            FROM unnest(CAST(:ids AS uuid[]),CAST(:marks AS numeric[]),CAST(:feedback AS text[]))
                AS v(id,mark,feedback)
            WHERE s.id=v.id AND s.tenant_id=:tenant AND s.assignment_id=:assignment
        """),
            dict(
                ids=[r.submission_id for r in rows],
                marks=[r.marks for r in rows],
                feedback=[r.feedback for r in rows],
                stamp=now,
                actor=self.actor,
                tenant=self.tenant_id,
                assignment=assignment.id,
            ),
        )

    def write_result_batch(self, exam, rows, existing, reason):
        stamp = self.clock()
        ids = []
        for row in rows:
            previous = existing.get(row.enrollment_id)
            key = previous.id if previous else uuid4()
            ids.append(key)
            self.session.add(
                GradingAudit(
                    tenant_id=self.tenant_id,
                    faculty_id=self.actor,
                    action="marks_entered",
                    target_type="assessment_results",
                    target_id=key,
                    previous_marks=previous.marks_obtained if previous else None,
                    new_marks=row.marks,
                    reason=reason,
                    ip_address=self.ip,
                )
            )
        self.session.execute(
            text("""
            INSERT INTO assessment_results
                (id,tenant_id,course_offering_id,assessment_id,enrollment_id,marks_obtained,
                 absent,published,updated_at)
            SELECT v.id,:tenant,:offering,:exam,v.enrollment,v.mark,v.mark IS NULL,:published,:stamp
            FROM unnest(CAST(:ids AS uuid[]),CAST(:enrollments AS uuid[]),CAST(:marks AS numeric[]))
                 AS v(id,enrollment,mark)
            ON CONFLICT (tenant_id,enrollment_id,assessment_id) DO UPDATE
            SET marks_obtained=EXCLUDED.marks_obtained, absent=EXCLUDED.absent,
                updated_at=EXCLUDED.updated_at
        """),
            dict(
                ids=ids,
                tenant=self.tenant_id,
                offering=exam.course_offering_id,
                exam=exam.id,
                enrollments=[r.enrollment_id for r in rows],
                marks=[r.marks for r in rows],
                published=exam.published,
                stamp=stamp,
            ),
        )
        for row in existing.values():
            self.session.expire(row)

    def limit(self):
        return (
            self.session.scalar(
                select(Tenant.submission_upload_limit_mb).where(Tenant.id == self.tenant_id)
            )
            * 1024
            * 1024
        )

    def listing(self, oid, status, search, page, size):
        q = self.owned(Assignment)
        if oid:
            self.course(oid)
            q = q.where(Assignment.course_offering_id == oid)
        if status:
            q = q.where(Assignment.status == status)
        if search:
            q = q.where(Assignment.title.icontains(search, autoescape=True))
        total = self.session.scalar(select(func.count()).select_from(q.subquery()))
        q = (
            q.join(CourseOffering, CourseOffering.id == Assignment.course_offering_id)
            .join(Course, Course.id == CourseOffering.course_id)
            .where(Course.tenant_id == self.tenant_id, CourseOffering.tenant_id == self.tenant_id)
            .outerjoin(
                Enrollment,
                (Enrollment.course_offering_id == Assignment.course_offering_id)
                & (Enrollment.tenant_id == self.tenant_id)
                & (Enrollment.status == "enrolled"),
            )
            .outerjoin(
                Submission,
                (Submission.assignment_id == Assignment.id)
                & (Submission.enrollment_id == Enrollment.id)
                & (Submission.tenant_id == self.tenant_id),
            )
            .add_columns(
                Course.code,
                func.count(Enrollment.id),
                func.count(Submission.id),
                func.count(Submission.id).filter(Submission.status == "graded"),
                Assignment.brief_content.is_not(None),
            )
            .options(defer(Assignment.brief_content))
            .group_by(Assignment.id, Course.code)
            .order_by(Assignment.deadline_at.desc(), Assignment.id)
        )
        return total, self.session.execute(q.offset((page - 1) * size).limit(size)).all()

    def semester_numbers(self, roster):
        """Use a student's same-term snapshot, falling back to the last prior result."""
        current = aliased(Enrollment)
        offering = aliased(CourseOffering)
        term = aliased(Term)
        q = (
            select(current.id, CourseResult.semester_number, Term.id == term.id)
            .select_from(current)
            .join(offering, offering.id == current.course_offering_id)
            .join(term, term.id == offering.term_id)
            .join(Enrollment, Enrollment.student_id == current.student_id)
            .join(CourseOffering, CourseOffering.id == Enrollment.course_offering_id)
            .join(Term, Term.id == CourseOffering.term_id)
            .join(CourseResult, CourseResult.enrollment_id == Enrollment.id)
            .where(
                current.id.in_(roster),
                *[
                    m.tenant_id == self.tenant_id
                    for m in (
                        current,
                        offering,
                        term,
                        Enrollment,
                        CourseOffering,
                        Term,
                        CourseResult,
                    )
                ],
                (Term.id == term.id) | (Term.start_date < term.start_date),
            )
            .order_by(Term.start_date.desc(), CourseResult.semester_number.desc())
        )
        numbers = {}
        for eid, number, same_term in self.session.execute(q):
            numbers.setdefault(eid, number if same_term else number + 1)
        return numbers

    def preview(self, oid, save=False):
        from app.grades.calculations import calculate_course

        self.session.flush()
        roster = self.roster(oid)
        exams = self.exams(oid)
        scale = self.session.scalars(
            self.scoped(GradeScale).order_by(GradeScale.minimum_percentage.desc())
        ).all()
        marks = {
            (r.enrollment_id, r.assessment_id): r
            for r in self.session.scalars(
                self.scoped(AssessmentResult).where(AssessmentResult.course_offering_id == oid)
            )
        }
        previous = {
            r.enrollment_id: r
            for r in self.session.scalars(
                self.scoped(CourseResult).where(CourseResult.enrollment_id.in_(roster))
            )
        }
        visible = bool(exams) and all(e.published for e in exams)
        numbers = (
            self.semester_numbers(roster)
            if save and visible and sum(e.weight for e in exams) == 100
            else {}
        )
        items = []
        for eid, student in roster.items():
            result = calculate_course(exams, {e.id: marks.get((eid, e.id)) for e in exams}, scale)
            items.append({**student, **(result or {})})
            if save:
                row = previous.get(eid)
                if result and visible:
                    if not row:
                        row = CourseResult(
                            tenant_id=self.tenant_id,
                            enrollment_id=eid,
                            semester_number=numbers.get(eid, 1),
                        )
                        self.session.add(row)
                    for field, value in result.items():
                        setattr(row, field, value)
                    row.published = True
                elif row:
                    row.published = False
        return items
