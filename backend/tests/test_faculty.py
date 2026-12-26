import pytest
from sqlalchemy.exc import IntegrityError
from test_student_endpoints import build_student_portal

from app.auth.models import User
from app.core.security import hash_password
from app.faculty.models import FacultyProfile, Instructor


def faculty_fixture(db):
    data = build_student_portal(db)
    password = hash_password("throwaway-password")
    for key, tenant, number in [("one", "a", 1), ("two", "a", 2), ("three", "b", 1)]:
        tid = data["tenant_" + tenant].id
        user = User(tenant_id=tid, username=key, password_hash=password, role="faculty")
        db.add(user)
        db.flush()
        profile = FacultyProfile(
            tenant_id=tid,
            user_id=user.id,
            employee_number=str(number),
            full_name=key,
            email=key + "@example.test",
            department_name="Computing",
            designation="Lecturer",
            status="active",
        )
        db.add(profile)
        db.flush()
        db.add(
            Instructor(
                tenant_id=tid,
                faculty_id=profile.id,
                course_offering_id=data["offerings"][tenant.upper(), number].id,
                role="primary",
            )
        )
        data[key] = profile
    db.commit()
    return data


def test_constraints(db_session):
    db = db_session
    d = faculty_fixture(db)
    one = d["one"]
    two = d["two"]
    for obj, field, value in [
        (one, "status", "unknown"),
        (one, "employee_number", two.employee_number),
        (one, "user_id", two.user_id),
        (one, "tenant_id", d["three"].tenant_id),
        (db.get(User, one.user_id), "role", "unknown"),
    ]:
        with pytest.raises(IntegrityError), db.begin_nested():
            setattr(obj, field, value)
            db.flush()
    for key, course, role in [
        ("one", ("A", 1), "primary"),
        ("one", ("B", 1), "assistant"),
        ("three", ("A", 2), "primary"),
        ("one", ("A", 2), "invalid"),
    ]:
        with pytest.raises(IntegrityError), db.begin_nested():
            db.add(
                Instructor(
                    tenant_id=one.tenant_id,
                    faculty_id=d[key].id,
                    course_offering_id=d["offerings"][course].id,
                    role=role,
                )
            )
            db.flush()


def test_faculty_login(db_session):
    from test_auth import login
    from test_student_endpoints import headers

    d = faculty_fixture(db_session)
    client = d["client"]
    body = login(client, username="one").json()
    assert body["profile"]["role"] == "faculty"
    auth = headers(body["access_token"])
    assert client.get("/api/v1/me", headers=auth).status_code == 403
    from app.core.config import settings
    from app.core.security import create_access_token

    mismatch = create_access_token(
        user_id=d["one"].user_id,
        tenant_id=d["one"].tenant_id,
        role="student",
        secret=settings.secret_key,
    )
    assert client.get("/api/v1/me", headers=headers(mismatch)).status_code == 401
    d["one"].status = "on_leave"
    db_session.commit()
    assert login(client, username="one").status_code == 200
    d["one"].status = "left"
    db_session.commit()
    assert login(client, username="one").status_code == 401
    assert client.get("/api/v1/me", headers=auth).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": body["refresh_token"]}
        ).status_code
        == 401
    )


def test_faculty_routes(db_session):
    from test_auth import login
    from test_student_endpoints import headers

    d = faculty_fixture(db_session)
    client = d["client"]
    auth = headers(login(client, username="one").json()["access_token"])

    def get(path):
        return client.get("/api/v1/faculty/" + path, headers=auth)

    assert get("me").json()["employee_number"] == "1"
    assert get("dashboard").json()["enrolled_count"] == 2
    rows = get("courses").json()
    assert len(rows) == 1
    path = "courses/" + rows[0]["offering_id"]
    assert get(path).json()["timetable"] == []
    roster = path + "/students"
    first = get(roster + "?page_size=1").json()
    assert first["total"] == 2
    assert set(first["items"][0]) == {
        "registration_number",
        "full_name",
        "program_name",
        "enrollment_status",
    }
    assert first["items"] != get(roster + "?page_size=1&page=2").json()["items"]
    assert get(roster + "?page_size=101").status_code == 422
    empty = d["offerings"]["A", 2, "B"]
    db_session.add(
        Instructor(
            tenant_id=empty.tenant_id,
            course_offering_id=empty.id,
            faculty_id=d["one"].id,
            role="assistant",
        )
    )
    db_session.commit()
    assert get(f"courses/{empty.id}/students").json()["items"] == []

    from app.academics.models import Term

    term = db_session.get(Term, empty.term_id)
    term.is_current = False
    db_session.commit()
    assert get("dashboard").json() == dict(
        term_name=None, offering_count=0, enrolled_count=0, classes=[], awaiting=[]
    )
    assert get("courses").json() == []
    assert len(get(f"courses?term_id={term.id}").json()) == 2
    foreign_term = d["offerings"]["B", 1].term_id
    assert get(f"courses?term_id={foreign_term}").json() == []
