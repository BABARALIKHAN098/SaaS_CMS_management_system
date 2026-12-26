from datetime import time, timedelta

from test_roll_call import DAY, NOW, today
from test_roll_call import school as school

from app.attendance.models import AttendanceAudit, AttendanceRecord, AttendanceSession
from app.attendance.worker import run_once
from app.student_features.models import AcademicCalendarEvent
from app.timetable.models import MakeupClass


def test_missed_classes_and_corrections(school, monkeypatch):
    d = school
    db = d["db_session"]
    tenant = d["tenant_a"]
    tenant.attendance_auto_absent_after_hours = 2
    tenant.attendance_edit_window_hours = 3
    d["tenant_b"].attendance_auto_absent_after_hours = 48
    oid = d["offerings"]["A", 1].id
    for hour, status in [(7, "scheduled"), (8, "cancelled")]:
        db.add(
            MakeupClass(
                tenant_id=tenant.id,
                course_offering_id=oid,
                class_date=DAY,
                start_time=time(hour),
                end_time=time(hour, 30),
                reason="Demo",
                status=status,
            )
        )
    d["enrollments"]["a2-owned"].enrolled_at = NOW.replace(hour=8)
    db.commit()
    assert run_once(db, lambda: NOW - timedelta(hours=3))["automatic"] == 0
    assert run_once(db, lambda: NOW) == dict(automatic=3, locked=0, failed=0)
    assert run_once(db, lambda: NOW) == dict(automatic=0, locked=0, failed=0)
    assert db.query(AttendanceSession).filter_by(tenant_id=d["tenant_b"].id).count() == 0
    assert (
        db.query(AttendanceRecord)
        .filter_by(source="auto_absent", marked_by="system", status="absent")
        .count()
        == 4
    )
    path, marks = today(d)
    assert len(marks) == 1
    response = d["client"].put(path, headers=d["auth"], json={"version": 1, "records": marks})
    assert response.status_code == 200, response.text
    assert response.json()["meeting"]["status"] == "submitted"
    assert db.query(AttendanceRecord).filter_by(source="faculty").count() == 1
    assert (
        db.query(AttendanceAudit).filter_by(previous_status="absent", new_status="present").count()
        == 1
    )
    assert run_once(db, lambda: NOW + timedelta(hours=3))["locked"] == 3
    assert db.query(AttendanceAudit).filter_by(action="lock").count() == 3
    assert run_once(db, lambda: NOW + timedelta(hours=4))["locked"] == 0


def test_deadline_and_holiday(school, monkeypatch):
    d = school
    db = d["db_session"]
    deadline = NOW + timedelta(hours=22)
    db.add(
        AcademicCalendarEvent(
            tenant_id=d["tenant_b"].id,
            category="holiday",
            title="Fictional holiday",
            starts_on=DAY,
            ends_on=DAY + timedelta(days=2),
        )
    )
    db.commit()
    path, marks = today(d)
    monkeypatch.setattr("app.faculty.roll_service.now_utc", lambda: deadline - timedelta(seconds=1))
    assert d["client"].put(path, headers=d["auth"], json=dict(records=marks)).status_code == 200
    assert run_once(db, lambda: deadline) == dict(automatic=1, locked=0, failed=0)
    assert db.query(AttendanceRecord).filter_by(class_date=DAY, status="present").count() == 2
    assert db.query(AttendanceSession).filter_by(tenant_id=d["tenant_b"].id).count() == 0
