from datetime import UTC, date, datetime, time
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from test_timetable_postgres import _tenant_enrollment
from test_timetable_postgres import postgres_session as postgres_session

from app.academics.models import Enrollment
from app.attendance.models import AttendanceAudit, AttendanceRecord, AttendanceSession
from app.tenants.models import Tenant
from app.timetable.models import ClassSession


def test_postgres_roll_constraints(postgres_session):
    db = postgres_session
    _tenant_enrollment(db, "alpha")
    _tenant_enrollment(db, "beta")
    db.flush()
    tenants = db.scalars(select(Tenant)).all()
    a, b = tenants
    enrollment = db.scalar(select(Enrollment).where(Enrollment.tenant_id == a.id))
    oid = enrollment.course_offering_id
    slot = ClassSession(
        tenant_id=a.id, course_offering_id=oid, weekday=0, start_time=time(8), end_time=time(9)
    )
    db.add(slot)
    db.flush()

    def reject(model, values, **changes):
        with pytest.raises(IntegrityError), db.begin_nested():
            db.add(model(**(values | changes)))
            db.flush()

    for attr in ("attendance_edit_window_hours", "attendance_auto_absent_after_hours"):
        for n in (0, 169):
            with pytest.raises(IntegrityError), db.begin_nested():
                setattr(a, attr, n)
                db.flush()
    day = date(2026, 4, 6)
    meeting = dict(
        tenant_id=a.id,
        course_offering_id=oid,
        class_date=day,
        start_time=slot.start_time,
        end_time=slot.end_time,
        kind="regular",
        source_id=slot.id,
        status="open",
    )
    for changes in (
        dict(tenant_id=b.id),
        dict(status="bad"),
        dict(kind="bad"),
        dict(end_time=time(7)),
        dict(source_id=uuid4()),
        dict(submitted_by_faculty_id=uuid4()),
    ):
        reject(AttendanceSession, meeting, **changes)
    obj = AttendanceSession(**meeting)
    db.add(obj)
    db.flush()
    reject(AttendanceSession, meeting)
    now = datetime.now(UTC)
    mark = dict(
        tenant_id=a.id,
        course_offering_id=oid,
        attendance_session_id=obj.id,
        enrollment_id=enrollment.id,
        class_date=day,
        marked_at=now,
        status="absent",
        marked_by="system",
        source="auto_absent",
    )
    for changes in (
        dict(tenant_id=b.id),
        dict(source="bad"),
        dict(status="late"),
        dict(class_date=date(2026, 4, 7)),
        dict(marked_by=None),
        dict(attendance_session_id=uuid4()),
    ):
        reject(AttendanceRecord, mark, **changes)
    saved = AttendanceRecord(**mark)
    db.add(saved)
    db.flush()
    reject(AttendanceRecord, mark)
    audit = dict(
        tenant_id=a.id,
        attendance_session_id=obj.id,
        attendance_record_id=saved.id,
        action="auto_absent",
        new_status="absent",
        changed_at=now,
    )
    for changes in (
        dict(action="bad"),
        dict(previous_status="bad"),
        dict(new_status="bad"),
        dict(tenant_id=b.id),
        dict(user_id=uuid4()),
        dict(attendance_record_id=uuid4()),
    ):
        reject(AttendanceAudit, audit, **changes)
