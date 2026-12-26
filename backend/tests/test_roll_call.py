from datetime import UTC, date, datetime, time

import pytest
from test_auth import login
from test_faculty import faculty_fixture
from test_student_endpoints import headers

from app.academics.models import Term
from app.timetable.models import ClassSession

BASE = "/api/v1/faculty/attendance/"
DAY = date(2026, 4, 6)
NOW = datetime(2026, 4, 6, 12, tzinfo=UTC)


@pytest.fixture
def school(db_session, monkeypatch):
    monkeypatch.setattr("app.faculty.roll_service.now_utc", lambda: NOW)
    d = faculty_fixture(db_session)
    for tenant in (d["tenant_a"], d["tenant_b"]):
        tenant.attendance_enabled_at = NOW.replace(hour=0)
    for key in [("A", 1), ("A", 2), ("B", 1)]:
        item = d["offerings"][key]
        term = db_session.get(Term, item.term_id)
        term.start_date = DAY
        term.end_date = date(2026, 5, 31)
        db_session.add(
            ClassSession(
                tenant_id=item.tenant_id,
                course_offering_id=item.id,
                weekday=0,
                start_time=time(9),
                end_time=time(10),
            )
        )
    db_session.commit()
    d["auth"] = headers(login(d["client"], username="one").json()["access_token"])
    return d


def test_attendance_isolation(school):
    d = school
    c = d["client"]
    auth = d["auth"]
    student = headers(d["token_a"])
    url = BASE + "classes?date=" + DAY.isoformat()
    assert c.get(url, headers=student).status_code == 403
    for key, slug, who in [(("A", 2), "demo-a", "two"), (("B", 1), "demo-b", "three")]:
        other = headers(login(c, slug, who).json()["access_token"])
        item = c.get(url, headers=other).json()["items"][0]
        path = BASE + "sessions/" + item["session_key"]
        assert c.get(path, headers=auth).status_code == 404
        assert c.put(path, headers=auth, json={"records": []}).status_code == 404
        offering = d["offerings"][key].id
        assert (
            c.get(
                f"/api/v1/faculty/courses/{offering}/attendance/summary", headers=auth
            ).status_code
            == 404
        )
    own = c.get(url, headers=auth).json()["items"]
    assert len(own) == 1
    path = BASE + "sessions/" + own[0]["session_key"]
    assert c.put(path, headers=student, json={"records": []}).status_code == 403
    for key in ("a1-threshold", "b1-owned"):
        forged = {"enrollment_id": str(d["enrollments"][key].id), "status": "present"}
        assert c.put(path, headers=auth, json={"records": [forged]}).status_code == 404
    from app.faculty.roll_repository import RollRepository

    assert (
        RollRepository(d["db_session"], d["tenant_b"].id).owned(
            d["one"].id, d["offerings"]["A", 1].id
        )
        is None
    )


def today(d):
    c = d["client"]
    auth = d["auth"]
    item = c.get(BASE + "classes", headers=auth).json()["items"][0]
    path = BASE + "sessions/" + item["session_key"]
    current = c.get(path, headers=auth).json()
    marks = [dict(enrollment_id=s["enrollment_id"], status="present") for s in current["students"]]
    return path, marks


def test_submit_and_correct(school, monkeypatch):
    from datetime import timedelta

    from app.attendance.models import AttendanceAudit, AttendanceRecord

    d = school
    db = d["db_session"]
    c = d["client"]
    auth = d["auth"]
    path, marks = today(d)
    assert len(marks) == 2

    def put(records, version=0):
        return c.put(path, headers=auth, json=dict(version=version, records=records))

    for other in ("a1-threshold", "b1-owned"):
        bad = marks[0] | dict(enrollment_id=str(d["enrollments"][other].id))
        assert put([bad, marks[1]]).status_code == 404
    assert put(marks[:1]).status_code == 422
    assert put(marks + marks[:1]).status_code == 422
    assert put([marks[0] | dict(status="bad"), marks[1]]).status_code == 422
    assert db.query(AttendanceAudit).count() == 0
    first = put(marks)
    assert first.status_code == 200, first.text
    assert first.json()["version"] == 1
    assert first.json()["remaining_seconds"] == 86400
    assert put(marks, 1).status_code == 200
    assert db.query(AttendanceAudit).count() == 2
    assert put(marks).status_code == 409
    marks[0].update(status="late", remark="Late arrival")
    edited = put(marks, 1)
    assert edited.status_code == 200, edited.text
    assert edited.json()["meeting"]["deadline"] == first.json()["meeting"]["deadline"]
    assert db.query(AttendanceAudit).count() == 3
    assert db.query(AttendanceRecord).filter_by(class_date=DAY, status="late").count() == 1
    student = c.get(
        "/api/v1/me/attendance/" + marks[0]["enrollment_id"], headers=headers(d["token_a"])
    )
    assert student.json()["items"][0]["remarks"] == "Late arrival"
    oid = d["offerings"]["A", 1].id
    summary = c.get(
        f"/api/v1/faculty/courses/{oid}/attendance/summary?at_risk_only=true", headers=auth
    ).json()
    assert summary["sessions_held"] == 13
    assert summary["total"] == 1
    assert summary["items"][0]["percent"] == 72.7
    assert set(summary["items"][0]) == {
        "registration_number",
        "full_name",
        "present",
        "late",
        "absent",
        "leave",
        "percent",
        "at_risk",
    }
    d["one"].status = "on_leave"
    db.commit()
    assert not c.get(path, headers=auth).json()["meeting"]["can_edit"]
    assert put(marks, 2).status_code == 403
    d["one"].status = "active"
    db.commit()
    monkeypatch.setattr("app.faculty.roll_service.now_utc", lambda: NOW + timedelta(hours=24))
    assert put(marks, 2).status_code == 409
    assert c.get(path, headers=auth).json()["meeting"]["status"] == "locked"


def test_schedule_and_eligibility(school):
    from app.timetable.models import MakeupClass

    d = school
    db = d["db_session"]
    c = d["client"]
    auth = d["auth"]
    oid = d["offerings"]["A", 1].id
    d["enrollments"]["a2-owned"].status = "dropped"
    d["enrollments"]["a1-enrolled"].enrolled_at = NOW
    db.add(
        MakeupClass(
            tenant_id=d["tenant_a"].id,
            course_offering_id=oid,
            class_date=DAY,
            start_time=time(11),
            end_time=time(12),
            reason="Demo",
            status="cancelled",
        )
    )
    db.commit()
    path, marks = today(d)
    assert marks == []
    assert c.put(path, json={"records": []}, headers=auth).status_code == 200
    for query, state in [("", "cancelled"), ("?date=2026-04-13", "not_started")]:
        item = c.get(BASE + "classes" + query, headers=auth).json()["items"][-1]
        assert item["status"] == state
        assert (
            c.put(
                BASE + "sessions/" + item["session_key"], headers=auth, json={"records": []}
            ).status_code
            == 422
        )


def test_assistant_versioning_and_public_fields(school, monkeypatch):
    from app.attendance.models import AttendanceAudit, AttendanceSession
    from app.faculty.models import Instructor

    d = school
    db = d["db_session"]
    c = d["client"]
    oid = d["offerings"]["A", 1].id
    teacher = d["auth"]
    db.add(
        Instructor(
            tenant_id=d["tenant_a"].id,
            course_offering_id=oid,
            faculty_id=d["two"].id,
            role="assistant",
        )
    )
    db.commit()
    assistant = headers(login(c, username="two").json()["access_token"])
    path, marks = today(d)
    roster = c.get(path, headers=teacher).json()
    assert set(roster) == {"meeting", "students", "remaining_seconds", "server_time", "version"}
    assert set(roster["students"][0]) == {
        "registration_number",
        "full_name",
        "enrollment_id",
        "status",
        "remark",
    }
    assert set(roster["meeting"]) == {
        "offering_id",
        "session_key",
        "class_date",
        "code",
        "title",
        "section",
        "start_time",
        "end_time",
        "room",
        "kind",
        "status",
        "can_edit",
        "deadline",
    }
    body = dict(records=marks, version=roster["version"])
    assert c.put(path, headers=assistant, json=body).status_code == 200
    assert db.query(AttendanceSession).one().submitted_by_faculty_id == d["two"].id
    marks[0]["status"] = "absent"
    stale = c.put(path, headers=teacher, json=body)
    assert stale.status_code == 409 and stale.json()["code"] == "attendance_changed"
    assert set(stale.json()) == {"code", "message", "request_id"}
    assert c.put(path, headers=teacher, json=body | dict(version=1)).status_code == 200
    audit = db.query(AttendanceAudit).filter_by(action="correct").one()
    assert audit.user_id == d["one"].user_id and audit.ip_address
    assert (audit.previous_status, audit.new_status) == ("present", "absent")
    url = f"/api/v1/faculty/courses/{oid}/attendance/summary?page_size=1"
    first = c.get(url + "&order=asc", headers=assistant).json()
    assert set(first) == {
        "total",
        "items",
        "sessions_held",
        "page",
        "page_size",
        "average",
        "at_risk_count",
        "minimum_percent",
    }
    last = c.get(url + "&order=desc", headers=teacher).json()
    assert first["total"] == last["total"] == 2
    assert first["items"][0]["percent"] < last["items"][0]["percent"]
    assert c.get(url + "&page=2", headers=teacher).json()["items"] == last["items"]
    d["tenant_a"].timezone = "Asia/Karachi"
    db.commit()
    monkeypatch.setattr("app.faculty.roll_service.now_utc", lambda: NOW.replace(hour=20))
    classes = c.get(BASE + "classes", headers=teacher).json()
    assert set(classes) == {"day", "timezone", "items"}
    assert classes["day"] == "2026-04-07"
