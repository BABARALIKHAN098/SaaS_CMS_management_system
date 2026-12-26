from sqlalchemy import func, select, union_all

from app.academics.models import (
    Course,
    Enrollment,
    Program,
    Student,
    Term,
)
from app.academics.models import (
    CourseOffering as Offering,
)
from app.core.repository import BaseRepository
from app.faculty.models import FacultyProfile, Instructor
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, MakeupClass


class FacultyRepository(BaseRepository[FacultyProfile]):
    def __init__(self, session, tenant_id):
        super().__init__(session, tenant_id, FacultyProfile)

    def active_profile(self, user_id):
        return self.session.scalar(
            select(FacultyProfile).where(
                FacultyProfile.tenant_id == self.tenant_id,
                FacultyProfile.user_id == user_id,
                FacultyProfile.status != "left",
            )
        )

    def assigned(self, faculty_id):
        return select(Instructor.course_offering_id).where(
            Instructor.tenant_id == self.tenant_id,
            Instructor.faculty_id == faculty_id,
        )

    def courses(self, faculty_id, term_id=None, offering_id=None):
        count = (
            select(func.count(Enrollment.id))
            .where(
                Enrollment.tenant_id == Offering.tenant_id,
                Enrollment.course_offering_id == Offering.id,
                Enrollment.status == "enrolled",
            )
            .scalar_subquery()
        )
        query = (
            select(
                Offering.id.label("offering_id"),
                Course.code,
                Course.title,
                Course.credit_hours,
                Offering.section,
                Offering.room,
                Term.name.label("term_name"),
                count.label("enrolled_count"),
            )
            .join(Course, Course.id == Offering.course_id)
            .join(Term, Term.id == Offering.term_id)
            .where(
                Offering.id.in_(self.assigned(faculty_id)),
                Course.tenant_id == Offering.tenant_id,
                Term.tenant_id == Offering.tenant_id,
            )
        )
        if offering_id:
            query = query.where(Offering.id == offering_id)
        else:
            query = query.where(Term.id == term_id if term_id else Term.is_current.is_(True))
        return self.session.execute(query.order_by(Course.code, Offering.section)).mappings().all()

    def totals(self, faculty_id, term_id):
        return self.session.execute(
            select(func.count(func.distinct(Offering.id)), func.count(Enrollment.id))
            .select_from(Offering)
            .outerjoin(
                Enrollment,
                (Enrollment.course_offering_id == Offering.id)
                & (Enrollment.tenant_id == Offering.tenant_id)
                & (Enrollment.status == "enrolled"),
            )
            .where(Offering.id.in_(self.assigned(faculty_id)), Offering.term_id == term_id)
        ).one()

    def current_term(self):
        return self.session.execute(
            select(Term.id, Term.name, Tenant.timezone)
            .join(Tenant, Tenant.id == Term.tenant_id)
            .where(Term.tenant_id == self.tenant_id, Term.is_current.is_(True))
        ).first()

    def schedule(self, ids, today=None):
        def slots(model):
            return select(
                model.course_offering_id.label("offering_id"),
                model.start_time,
                model.end_time,
                model.room,
            ).where(model.tenant_id == self.tenant_id, model.course_offering_id.in_(ids))

        if today is None:
            query = (
                slots(ClassSession)
                .add_columns(ClassSession.weekday)
                .order_by(ClassSession.weekday, ClassSession.start_time)
            )
        else:
            query = union_all(
                slots(ClassSession).where(ClassSession.weekday == today.weekday()),
                slots(MakeupClass).where(
                    MakeupClass.class_date == today, MakeupClass.status == "scheduled"
                ),
            ).order_by("start_time")
        return self.session.execute(query).mappings().all()

    def roster(self, offering_id, page, size):
        query = (
            select(
                Student.registration_number,
                Student.full_name,
                Program.name.label("program_name"),
                Enrollment.status.label("enrollment_status"),
            )
            .select_from(Enrollment)
            .join(Student, Student.id == Enrollment.student_id)
            .join(Program, Program.id == Student.program_id)
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Student.tenant_id == self.tenant_id,
                Program.tenant_id == self.tenant_id,
                Enrollment.course_offering_id == offering_id,
                Enrollment.status == "enrolled",
            )
            .order_by(Student.registration_number)
        )
        return self.session.execute(query.limit(size).offset((page - 1) * size)).mappings().all()
