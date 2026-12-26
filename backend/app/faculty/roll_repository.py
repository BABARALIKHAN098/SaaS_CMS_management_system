from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, bindparam, func, insert, literal, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY

from app.academics.models import Course, Enrollment, Student, Term
from app.academics.models import CourseOffering as Offering
from app.attendance.models import (
    AttendanceAudit as Audit,
)
from app.attendance.models import (
    AttendanceRecord as Record,
)
from app.attendance.models import (
    AttendanceSession as Roll,
)
from app.faculty.models import Instructor
from app.faculty.repository import FacultyRepository
from app.student_features.models import AcademicCalendarEvent as Calendar
from app.tenants.models import Tenant
from app.timetable.models import ClassSession, MakeupClass


def _insert_roster_rows(conn, table, rows, per_student):
    if conn.dialect.name != "postgresql":
        conn.execute(insert(table), rows)
        return
    # Each row in this save shares one session, actor, source and timestamp.
    # Send those values only once, and unnest the student-specific fields.
    params = []
    for name in per_student:
        items = [row[name] for row in rows]
        params.append(literal(items, type_=ARRAY(table.c[name].type)))
    batch = func.unnest(*params).table_valued(*per_student).render_derived()
    cols = list(rows[0])
    fields = [
        batch.c[name] if name in per_student else literal(rows[0][name], type_=table.c[name].type)
        for name in cols
    ]
    conn.execute(insert(table).from_select(cols, select(*fields), include_defaults=False))


class RollRepository(FacultyRepository):
    def tenant(self):
        return self.session.scalar(select(Tenant).where(Tenant.id == self.tenant_id))

    def owned(self, faculty_id, offering_id, lock=False):
        query = select(Instructor).where(
            Instructor.tenant_id == self.tenant_id,
            Instructor.faculty_id == faculty_id,
            Instructor.course_offering_id == offering_id,
        )
        if lock:
            query = query.with_for_update()
        return self.session.scalar(query)

    def lock_offering(self, offering_id):
        # Serialize initial submissions even before a session row exists.
        return self.session.scalar(
            select(Tenant)
            .join(Offering, Offering.tenant_id == Tenant.id)
            .where(Tenant.id == self.tenant_id, Offering.id == offering_id)
            .with_for_update(of=Offering)
            .execution_options(populate_existing=True)
        )

    def meetings(self, first, last, *, faculty_id=None, offering_id=None, lock=False):
        def slots(model):
            query = (
                select(model, Offering, Course, Term)
                .select_from(model)
                .join(Offering, Offering.id == model.course_offering_id)
                .join(Course, Course.id == Offering.course_id)
                .join(Term, Term.id == Offering.term_id)
                .where(
                    model.tenant_id == self.tenant_id,
                    Offering.tenant_id == self.tenant_id,
                    Course.tenant_id == self.tenant_id,
                    Term.tenant_id == self.tenant_id,
                    Term.start_date <= last,
                    Term.end_date >= first,
                )
            )
            if offering_id is not None:
                query = query.where(Offering.id == offering_id)
            if faculty_id is not None:
                query = query.where(Offering.id.in_(self.assigned(faculty_id)))
            if model is MakeupClass:
                query = query.where(model.class_date.between(first, last))
            elif first == last:
                query = query.where(model.weekday == first.weekday())
            return self.session.execute(query).all()

        holidays = self.session.execute(
            select(Calendar.starts_on, Calendar.ends_on).where(
                Calendar.tenant_id == self.tenant_id,
                Calendar.category == "holiday",
                Calendar.starts_on <= last,
                Calendar.ends_on >= first,
            )
        ).all()
        query = select(Roll).where(
            Roll.tenant_id == self.tenant_id, Roll.class_date.between(first, last)
        )
        if faculty_id is not None:
            query = query.where(Roll.course_offering_id.in_(self.assigned(faculty_id)))
        if offering_id is not None:
            query = query.where(Roll.course_offering_id == offering_id)
        if lock:
            query = query.with_for_update()
        rolls = {
            (r.course_offering_id, r.class_date, r.start_time): r
            for r in self.session.scalars(query.execution_options(populate_existing=True))
        }
        from app.faculty.roll_service import Meeting

        meetings = {}
        for slot, offering, course, term in slots(ClassSession) + slots(MakeupClass):
            start = max(first, term.start_date)
            end = min(last, term.end_date)
            if isinstance(slot, ClassSession):
                offset = (slot.weekday - start.weekday()) % 7
                days = (start + timedelta(days=i) for i in range(offset, (end - start).days + 1, 7))
            else:
                days = [slot.class_date] if start <= slot.class_date <= end else []
            for day in days:
                key = offering.id, day, slot.start_time
                roll = rolls.get(key)
                blocked = any(a <= day <= b for a, b in holidays)
                meeting = Meeting(day, slot, offering, course, roll, blocked)
                if key in meetings or (roll and roll.source_id != slot.id):
                    # Ambiguous timetable sources must never trigger an absence.
                    meeting.cancelled = True
                meetings[key] = meeting
        return sorted(meetings.values(), key=lambda m: (m.day, m.slot.start_time, m.course.code))

    def roster_at(self, meeting, start):
        record_id = meeting.roll.id if meeting.roll else None
        join = and_(
            Record.tenant_id == self.tenant_id,
            Record.enrollment_id == Enrollment.id,
            Record.attendance_session_id == record_id,
            Record.attendance_session_id.is_not(None),
        )
        return self.session.execute(
            select(Enrollment.id, Student.registration_number, Student.full_name, Record)
            .select_from(Enrollment)
            .join(Student, Student.id == Enrollment.student_id)
            .outerjoin(Record, join)
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Student.tenant_id == self.tenant_id,
                Enrollment.course_offering_id == meeting.offering.id,
                Enrollment.enrolled_at <= start,
                or_(
                    Enrollment.ended_at > start,
                    and_(Enrollment.ended_at.is_(None), Enrollment.status == "enrolled"),
                ),
            )
            .order_by(Student.registration_number)
            .execution_options(populate_existing=True)
        ).all()

    def totals_for(self, oid):
        counts = [
            func.count(Record.id).filter(Record.status == key).label(key)
            for key in ("present", "late", "absent", "leave")
        ]
        return (
            self.session.execute(
                select(Student.registration_number, Student.full_name, *counts)
                .select_from(Enrollment)
                .join(Student, Student.id == Enrollment.student_id)
                .outerjoin(
                    Record,
                    and_(Record.tenant_id == self.tenant_id, Record.enrollment_id == Enrollment.id),
                )
                .where(
                    Enrollment.tenant_id == self.tenant_id,
                    Student.tenant_id == self.tenant_id,
                    Enrollment.course_offering_id == oid,
                    Enrollment.status == "enrolled",
                )
                .group_by(Student.id, Student.registration_number, Student.full_name)
                .order_by(Student.registration_number)
            )
            .mappings()
            .all()
        )

    def sessions_held(self, oid):
        # Count legacy dates only once, excluding dates already represented by sessions.
        legacy = (
            select(func.count(func.distinct(Record.class_date)))
            .join(Enrollment, Record.enrollment_id == Enrollment.id)
            .where(
                Record.tenant_id == self.tenant_id,
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.course_offering_id == oid,
                Record.attendance_session_id.is_(None),
                ~select(Roll.id)
                .where(
                    Roll.tenant_id == self.tenant_id,
                    Roll.course_offering_id == oid,
                    Roll.class_date == Record.class_date,
                    Roll.status != "open",
                )
                .exists(),
            )
            .scalar_subquery()
        )
        return self.session.scalar(
            select(func.count(Roll.id) + legacy).where(
                Roll.tenant_id == self.tenant_id,
                Roll.course_offering_id == oid,
                Roll.status != "open",
            )
        )

    def persist(self, roll, created, changed, audits):
        self.session.add(roll)
        self.session.flush()
        conn = self.session.connection()
        if created:
            _insert_roster_rows(
                conn, Record.__table__, created, ("id", "enrollment_id", "status", "remarks")
            )
        if changed:
            table = Record.__table__
            stmt = update(table).where(
                table.c.tenant_id == self.tenant_id,
                table.c.attendance_session_id == roll.id,
            )
            if conn.dialect.name == "postgresql":
                # Use one UPDATE FROM for the entire roster, with typed arrays so
                # even a batch of entirely null remarks has a stable query plan.
                batch = (
                    func.unnest(
                        bindparam("ids", type_=ARRAY(table.c.id.type)),
                        bindparam("statuses", type_=ARRAY(table.c.status.type)),
                        bindparam("remarks_batch", type_=ARRAY(table.c.remarks.type)),
                    )
                    .table_valued("rid", "new_status", "new_remark")
                    .render_derived()
                )
                stmt = stmt.where(table.c.id == batch.c.rid).values(
                    status=batch.c.new_status,
                    remarks=batch.c.new_remark,
                    marked_at=changed[0]["marked_at"],
                    marked_by=changed[0]["marked_by"],
                    source=changed[0]["source"],
                )
                conn.execute(
                    stmt,
                    {
                        "ids": [r["record_key"] for r in changed],
                        "statuses": [r["status"] for r in changed],
                        "remarks_batch": [r["remarks"] for r in changed],
                    },
                )
            else:
                conn.execute(stmt.where(table.c.id == bindparam("record_key")), changed)
        if audits:
            for audit in audits:
                audit["id"] = uuid4()
            _insert_roster_rows(
                conn,
                Audit.__table__,
                audits,
                ("id", "attendance_record_id", "previous_status", "new_status"),
            )
