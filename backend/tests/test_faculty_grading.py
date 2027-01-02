from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from test_assignments import freeze_clock, pdf_bytes
from test_auth import login
from test_faculty import faculty_fixture
from test_student_endpoints import headers

from app.grades.models import GradeScale


@pytest.fixture
def portal(db_session):
    d = faculty_fixture(db_session)
    client = d["client"]
    auth = headers(login(client, username="one").json()["access_token"])

    def call(method, path, status=200, **kwargs):
        response = client.request(method, "/api/v1/faculty/" + path, headers=auth, **kwargs)
        assert response.status_code == status, (path, response.text[:300])
        return response.json() if "json" in response.headers.get("content-type", "") else response

    return d, call, "courses/" + str(d["offerings"]["A", 1].id)


def test_grading_journey(portal, db_session):
    d, call, course = portal
    now = datetime.now(UTC)
    freeze_clock(d, now)
    data = dict(
        title="Project",
        assignment_type="project",
        total_marks="12.50",
        starts_at=(now - timedelta(hours=1)).isoformat(),
        deadline_at=(now + timedelta(hours=1)).isoformat(),
    )
    a = call("POST", course + "/assignments", 201, json=data)
    path = "assignments/" + a["id"]
    student = "/api/v1/me/" + path
    client = d["client"]
    auth = headers(d["token_a"])
    assert client.get(student, headers=auth).status_code == 404
    call("PUT", path + "/brief", 422, files={"file": ("fake.pdf", b"bad")})
    pdf = pdf_bytes()
    call("PUT", path + "/brief", files={"file": ("brief.pdf", pdf)})
    assert call("GET", path + "/brief").content == pdf
    call("DELETE", path + "/brief")
    call("POST", path + "/publish")
    call("PATCH", path, 409, json={"deadline_at": now.isoformat()})
    assert client.get(student, headers=auth).status_code == 200
    assert client.post(
        student + "/submission", headers=auth, files={"file": ("work.pdf", pdf)}
    ).is_success
    assert call("GET", "assignments?search=Project")["items"][0]["submitted"] == 1
    roster = path + "/submissions"
    rows = call("GET", roster)["items"]
    sid = next(r["submission_id"] for r in rows if r["submission_id"])
    sub = roster + "/" + sid
    call("GET", sub + "/file", 409)
    call("PUT", sub + "/grade", 409, json={"marks": 1})
    freeze_clock(d, now + timedelta(hours=1))
    assert call("GET", sub + "/file").content == pdf
    call("POST", path + "/grades/publish", 409)
    call("PUT", sub + "/grade", 422, json={"marks": 13})
    call(
        "PUT",
        path + "/grades",
        404,
        json={
            "rows": [
                {"submission_id": sid, "marks": 2},
                {"submission_id": str(uuid4()), "marks": 3},
            ]
        },
    )
    assert all(r["marks"] is None for r in call("GET", roster)["items"])
    call("PUT", sub + "/grade", json={"marks": "10.25", "feedback": "Well done"})
    assert client.get(student, headers=auth).json()["feedback"] is None
    call("POST", path + "/grades/publish")
    visible = client.get(student, headers=auth).json()
    assert visible["feedback"] == "Well done" and visible["marks_obtained"] == "10.25"
    call("PUT", sub + "/grade", 422, json={"marks": 11})
    call("POST", path + "/grades/unpublish")
    assert client.get(student, headers=auth).json()["marks_obtained"] is None
    call("POST", path + "/close")
    d["one"].status = "on_leave"
    db_session.commit()
    call("GET", path)
    call("POST", path + "/grades/publish", 403)


def test_exam_journey(portal, db_session):
    d, call, course = portal
    db_session.add(
        GradeScale(
            tenant_id=d["tenant_a"].id,
            minimum_percentage=0,
            letter_grade="C",
            grade_points=2,
            failed=False,
        )
    )
    db_session.commit()
    payload = dict(name="Final", category="Exam", weight=100, total_marks=50)
    exam = call("POST", course + "/assessments", 201, json=payload)
    call("POST", course + "/assessments", 422, json=payload)
    path = "assessments/" + exam["id"]
    assert len(call("GET", course + "/assessments")["items"]) == 1
    grid = call("GET", path + "/marks")["items"]
    assert len(grid) == 2
    eid = str(d["enrollments"]["a1-enrolled"].id)
    other = next(r["enrollment_id"] for r in grid if r["enrollment_id"] != eid)
    row = dict(enrollment_id=eid, marks=40)
    call("PUT", path + "/marks", 422, json={"rows": [row, row]})
    call("PUT", path + "/marks", 422, json={"rows": [dict(row, marks=51)]})
    call("PUT", path + "/marks", json={"rows": [row]})
    call("POST", path + "/publish", 409)
    call("PUT", path + "/marks", json={"rows": [dict(enrollment_id=other, absent=True)]})
    preview = call("GET", path + "/preview")["items"]
    assert {r["enrollment_id"]: r["total"] for r in preview} == {eid: "80.00", other: "0.00"}
    call("POST", path + "/publish")
    student = "/api/v1/me/grades/" + eid
    assert d["client"].get(student, headers=headers(d["token_a"])).json()["total"] == "80.00"
    call("PUT", path + "/marks", 422, json={"rows": [row]})
    call("PUT", path + "/marks", json={"rows": [dict(row, marks=45)], "reason": "Review"})
    call("POST", path + "/unpublish")
    assert d["client"].get(student, headers=headers(d["token_a"])).json()["assessments"] == []
    call("DELETE", path, 409)


def test_linked_release_and_assistant(portal, db_session):
    from sqlalchemy import select

    from app.assignments.models import GradingAudit
    from app.faculty.models import Instructor

    d, call, course = portal
    now = datetime.now(UTC)
    freeze_clock(d, now)
    exam = call(
        "POST",
        course + "/assessments",
        201,
        json=dict(name="Linked", category="Quiz", weight=20, total_marks=20),
    )
    grid = "assessments/" + exam["id"]
    work = call(
        "POST",
        course + "/assignments",
        201,
        json=dict(
            title="Linked",
            assignment_type="quiz",
            total_marks=20,
            assessment_id=exam["id"],
            starts_at=(now + timedelta(hours=1)).isoformat(),
            deadline_at=(now + timedelta(hours=2)).isoformat(),
        ),
    )
    path = "assignments/" + work["id"]
    call("POST", path + "/publish")
    auth = headers(d["token_a"])
    client = d["client"]
    student = "/api/v1/me/" + path
    assert client.get(student, headers=auth).status_code == 404
    freeze_clock(d, now + timedelta(hours=1))
    assert not any(r["can_mark_absent"] for r in call("GET", grid + "/marks")["items"])
    assert client.post(
        student + "/submission", headers=auth, files={"file": ("x.pdf", pdf_bytes())}
    ).is_success
    freeze_clock(d, now + timedelta(hours=2))
    db_session.add(
        Instructor(
            tenant_id=d["tenant_a"].id,
            faculty_id=d["two"].id,
            course_offering_id=d["offerings"]["A", 1].id,
            role="assistant",
        )
    )
    db_session.commit()
    assistant = headers(login(client, username="two").json()["access_token"])
    roster = call("GET", path + "/submissions")["items"]
    sid = next(r["submission_id"] for r in roster if r["submission_id"])
    missing = next(r["enrollment_id"] for r in roster if not r["submission_id"])
    eligible = [
        r["enrollment_id"] for r in call("GET", grid + "/marks")["items"] if r["can_mark_absent"]
    ]
    assert eligible == [missing]
    payload = {"rows": [dict(submission_id=sid, marks="12.75", feedback="Private note")]}
    assert client.put(
        "/api/v1/faculty/" + path + "/grades", headers=assistant, json=payload
    ).is_success
    call("POST", path + "/grades/publish", 409)
    call("PUT", grid + "/marks", json={"rows": [dict(enrollment_id=missing, absent=True)]})
    call("POST", path + "/grades/publish")
    assert all(r["published"] for r in call("GET", grid + "/marks")["items"])
    assert client.get(student, headers=auth).json()["marks_obtained"] == "12.75"
    call("PUT", path + "/submissions/" + sid + "/grade", json={"marks": 13, "reason": "Review"})
    audit = db_session.scalar(select(GradingAudit).where(GradingAudit.action == "grade_changed"))
    assert (str(audit.previous_marks), str(audit.new_marks), audit.reason) == (
        "12.75",
        "13.00",
        "Review",
    )
    call("POST", grid + "/unpublish")
    assert client.get(student, headers=auth).json()["marks_obtained"] is None
