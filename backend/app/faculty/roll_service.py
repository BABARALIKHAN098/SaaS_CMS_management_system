import base64
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from app.academics.models import Course, CourseOffering
from app.attendance.calculations import calculate_attendance
from app.attendance.models import AttendanceSession
from app.faculty.roll_schemas import (
    ClassItem,
    CourseAttendance,
    RollCall,
    RollStudent,
    StudentTotals,
)
from app.timetable.models import ClassSession, MakeupClass


def now_utc():
    return datetime.now(UTC)


def utc(value):
    return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)


def decode_key(key):
    try:
        oid, day, start = (
            base64.b64decode(key + "=" * (-len(key) % 4), altchars=b"-_", validate=True)
            .decode("ascii")
            .split("/")
        )
        return UUID(oid), date.fromisoformat(day), time.fromisoformat(start)
    except (ValueError, UnicodeError):
        raise HTTPException(404, "not_found") from None


@dataclass
class Meeting:
    day: date
    slot: ClassSession | MakeupClass
    offering: CourseOffering
    course: Course
    roll: AttendanceSession | None
    holiday: bool
    cancelled: bool = False

    @property
    def key(self):
        raw = f"{self.offering.id}/{self.day}/{self.slot.start_time}"
        return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")

    @property
    def kind(self):
        return "regular" if isinstance(self.slot, ClassSession) else "makeup"

    def instant(self, clock, tenant):
        return datetime.combine(self.day, clock, ZoneInfo(tenant.timezone)).astimezone(UTC)

    def start(self, tenant):
        return self.instant(self.slot.start_time, tenant)

    def due(self, tenant):
        return self.instant(self.slot.end_time, tenant) + timedelta(
            hours=tenant.attendance_auto_absent_after_hours
        )

    def state(self, tenant, now):
        if self.cancelled or getattr(self.slot, "status", None) == "cancelled":
            return "cancelled"
        if self.holiday:
            return "holiday"
        if self.roll and self.roll.status != "open":
            if self.roll.edit_until and now >= utc(self.roll.edit_until):
                return "locked"
            return self.roll.status
        if self.start(tenant) < utc(tenant.attendance_enabled_at) and not self.roll:
            return "locked"
        return "not_started" if now < self.start(tenant) else "open"

    def item(self, tenant, now, active):
        state = self.state(tenant, now)
        deadline = None
        if state in {"submitted", "auto_absent"}:
            deadline = utc(self.roll.edit_until)
        elif state == "open":
            deadline = self.due(tenant)
        return ClassItem(
            session_key=self.key,
            offering_id=self.offering.id,
            class_date=self.day,
            code=self.course.code,
            title=self.course.title,
            section=self.offering.section,
            start_time=self.slot.start_time,
            end_time=self.slot.end_time,
            room=self.slot.room or self.offering.room,
            kind=self.kind,
            status=state,
            deadline=deadline,
            can_edit=active and deadline is not None and now < deadline,
        )


def get_meeting(repo, faculty_id, key, write=False):
    oid, day, start = decode_key(key)
    if not repo.owned(faculty_id, oid, lock=write):
        raise HTTPException(404, "not_found")
    if write:
        repo.lock_offering(oid)
    for meeting in repo.meetings(day, day, offering_id=oid, lock=write):
        if meeting.slot.start_time == start and meeting.key == key:
            return meeting
    raise HTTPException(404, "not_found")


def roster_view(meeting, tenant, now, active, rows, marks=None):
    item = meeting.item(tenant, now, active)
    students = []
    for eid, number, name, record in rows:
        mark = marks[eid] if marks is not None else record
        students.append(
            RollStudent(
                enrollment_id=eid,
                registration_number=number,
                full_name=name,
                status=mark.status if mark else None,
                remark=(mark.remark if marks is not None else mark.remarks) if mark else None,
            )
        )
    seconds = (item.deadline - now).total_seconds() if item.deadline else 0
    return RollCall(
        meeting=item,
        version=meeting.roll.version if meeting.roll else 0,
        server_time=now,
        remaining_seconds=max(0, int(seconds)),
        students=students,
    )


def validate_roster(rows, body):
    marks = {r.enrollment_id: r for r in body.records}
    eligible = {row.id for row in rows}
    if marks.keys() - eligible:
        raise HTTPException(404, "not_found")
    if marks.keys() != eligible or len(body.records) != len(marks):
        raise HTTPException(422, "incomplete_roster")
    return marks


def save(repo, meeting, tenant, now, rows, *, context=None, marks=None, ip=None):
    automatic = context is None
    source = "auto_absent" if automatic else "faculty"
    actor = None if automatic else context.user_id
    roll = meeting.roll
    if roll is None:
        roll = AttendanceSession(
            id=uuid4(),
            tenant_id=tenant.id,
            course_offering_id=meeting.offering.id,
            class_date=meeting.day,
            start_time=meeting.slot.start_time,
            end_time=meeting.slot.end_time,
            kind=meeting.kind,
            source_id=meeting.slot.id,
            status="open",
            version=0,
        )
        meeting.roll = roll
    initial = roll.status == "open"
    created, changed, audits = [], [], []
    action = "auto_absent" if automatic else ("submit" if initial else "correct")

    def audit(rid, old, new):
        audits.append(
            dict(
                tenant_id=tenant.id,
                attendance_session_id=roll.id,
                attendance_record_id=rid,
                user_id=actor,
                action=action,
                previous_status=old,
                new_status=new,
                changed_at=now,
                ip_address=ip,
            )
        )

    for eid, _, _, record in rows:
        status = "absent" if automatic else marks[eid].status
        remark = None if automatic else marks[eid].remark
        if record and record.status == status and record.remarks == remark:
            continue
        values = dict(
            status=status,
            remarks=remark,
            marked_by=str(actor) if actor else "system",
            marked_at=now,
            source=source,
        )
        if record:
            changed.append(dict(values, record_key=record.id))
            audit(record.id, record.status, status)
        else:
            rid = uuid4()
            created.append(
                dict(
                    values,
                    id=rid,
                    tenant_id=tenant.id,
                    enrollment_id=eid,
                    attendance_session_id=roll.id,
                    course_offering_id=meeting.offering.id,
                    class_date=meeting.day,
                )
            )
            audit(rid, None, status)
    if not initial and not audits:
        return
    if not audits:
        audit(None, None, None)
    if initial:
        roll.edit_until = now + timedelta(hours=tenant.attendance_edit_window_hours)
    if not automatic and roll.submitted_at is None:
        roll.submitted_at = now
        roll.submitted_by_faculty_id = context.faculty_id
    roll.status = "auto_absent" if automatic else "submitted"
    roll.version += 1
    repo.persist(roll, created, changed, audits)


def summary(repo, oid, minimum, page, size, risk_only, order):
    items = []
    for row in repo.totals_for(oid):
        counts = {name: row[name] for name in ("present", "absent", "late", "leave")}
        score = calculate_attendance(**counts, minimum_percent=minimum)
        items.append(StudentTotals(**row, percent=score.percent, at_risk=score.at_risk))
    scores = [i.percent for i in items if i.percent is not None]
    risk = [i for i in items if i.at_risk]
    visible = risk if risk_only else items
    direction = 1 if order == "asc" else -1
    visible.sort(key=lambda i: (i.percent is None, (i.percent or 0) * direction))
    return CourseAttendance(
        sessions_held=repo.sessions_held(oid),
        minimum_percent=minimum,
        average=round(sum(scores) / len(scores), 1) if scores else None,
        at_risk_count=len(risk),
        total=len(visible),
        items=visible[(page - 1) * size : page * size],
        page=page,
        page_size=size,
    )
