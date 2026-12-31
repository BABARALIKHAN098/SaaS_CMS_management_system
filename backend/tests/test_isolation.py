from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from test_auth import auth_client, login, seed_auth_fixture
from test_student_endpoints import build_student_portal
from test_student_endpoints import headers as auth_headers

from app.academics.models import Student
from app.assignments.models import Assignment
from app.auth.models import RefreshToken
from app.core.repository import BaseRepository
from app.core.security import create_access_token, hash_refresh_token

STUDENT_ROUTES = (
    "/api/v1/me",
    "/api/v1/me/enrollments",
    "/api/v1/me/enrollments/{id}",
    "/api/v1/me/attendance",
    "/api/v1/me/attendance/{id}",
    "/api/v1/me/theme",
    "/api/v1/me/dashboard",
    "/api/v1/me/timetable/week",
    "/api/v1/me/timetable/day",
    "/api/v1/me/timetable/makeup",
    "/api/v1/me/exams",
    "/api/v1/me/grades",
    "/api/v1/me/grades/{id}",
    "/api/v1/me/results",
    "/api/v1/me/fees/summary",
    "/api/v1/me/fees/ledger",
    "/api/v1/me/events",
    "/api/v1/me/events/{event_id}",
    "/api/v1/me/announcements",
    "/api/v1/me/notifications",
    "/api/v1/me/notifications/{notification_id}/read",
    "/api/v1/me/modules",
    "/api/v1/me/help-desk/tickets",
    "/api/v1/me/help-desk/tickets/{ticket_id}",
    "/api/v1/me/help-desk/tickets/{ticket_id}/messages",
    "/api/v1/me/library/search",
    "/api/v1/me/contacts",
    "/api/v1/me/calendar",
    "/api/v1/me/preferences",
    "/api/v1/me/enrollments/{id}/syllabus",
    "/api/v1/me/enrollments/{id}/contents",
    "/api/v1/me/enrollments/{id}/contents/{item_id}/file",
    "/api/v1/me/enrollments/{id}/online-classes",
    "/api/v1/me/assignments",
    "/api/v1/me/assignments/{assignment_id}",
    "/api/v1/me/assignments/{assignment_id}/brief",
    "/api/v1/me/assignments/{assignment_id}/submission",
)


PROTECTED_ROUTES = dict.fromkeys(STUDENT_ROUTES, "student")
PROTECTED_ROUTES.update(
    dict.fromkeys(
        (
            "/api/v1/faculty/attendance/classes",
            "/api/v1/faculty/attendance/sessions/{session_key}",
            "/api/v1/faculty/courses/{offering_id}/attendance/summary",
            "/api/v1/faculty/me",
            "/api/v1/faculty/dashboard",
            "/api/v1/faculty/courses",
            "/api/v1/faculty/courses/{offering_id}",
            "/api/v1/faculty/courses/{offering_id}/students",
        ),
        "faculty",
    )
)


def test_faculty_access(db_session):
    import re

    from test_faculty import faculty_fixture

    from app.faculty.repository import FacultyRepository
    from app.main import app

    d = faculty_fixture(db_session)
    client = d["client"]
    token = login(client, username="one").json()["access_token"]
    auth = auth_headers(token)
    roles = {re.sub(r"\{[^}]+\}", "{}", path): role for path, role in PROTECTED_ROUTES.items()}
    for path, methods in app.openapi()["paths"].items():
        allowed = roles.get(re.sub(r"\{[^}]+\}", "{}", path))
        if allowed:
            wrong = auth if allowed == "student" else auth_headers(d["token_a"])
            url = re.sub(r"\{[^}]+\}", str(uuid4()), path)
            for method in methods:
                assert client.request(method, url, headers=wrong).status_code == 403, path
    for key in [("B", 1), ("A", 2)]:
        url = "/api/v1/faculty/courses/" + str(d["offerings"][key].id)
        for suffix in ("", "/students"):
            assert client.get(url + suffix, headers=auth).status_code == 404
    # Exercise tenant scoping independently of globally unique instructor IDs.
    repo = FacultyRepository(db_session, d["tenant_b"].id)
    assert not repo.courses(d["one"].id)


def test_tenant_repository_rejects_real_cross_tenant_and_cross_student_ids(db_session):
    tenant_a, tenant_b, _, _, _, student_a, student_a2, student_b = seed_auth_fixture(db_session)

    tenant_a_repository = BaseRepository(db_session, tenant_a.id, Student)
    assert tenant_a_repository.get_by_id(student_a.id) is not None
    assert tenant_a_repository.get_by_id(student_a2.id) is not None
    assert tenant_a_repository.get_by_id(student_b.id) is None


def test_reusable_protected_route_suite_prevents_cross_tenant_and_cross_student(
    db_session,
):
    student_portal = build_student_portal(db_session)
    client = student_portal["client"]
    token_a = student_portal["token_a"]
    token_a2 = student_portal["token_a2"]
    token_b = student_portal["token_b"]
    now = datetime.now(UTC)
    assignment_a = Assignment(
        tenant_id=student_portal["tenant_a"].id,
        course_offering_id=student_portal["offerings"][("A", 3)].id,
        title="Fictional isolated assignment A",
        description="A fictional assignment.",
        total_marks=10,
        starts_at=now - timedelta(days=1),
        deadline_at=now + timedelta(days=30),
        availability="Available",
        brief_file_name="fictional-brief.pdf",
        brief_content=b"%PDF-1.7 fictional brief",
    )
    assignment_b = Assignment(
        tenant_id=student_portal["tenant_b"].id,
        course_offering_id=student_portal["offerings"][("B", 1)].id,
        title="Fictional isolated assignment B",
        description="A fictional assignment.",
        total_marks=10,
        starts_at=now - timedelta(days=1),
        deadline_at=now + timedelta(days=30),
        availability="Available",
    )
    db_session.add_all((assignment_a, assignment_b))
    db_session.commit()
    for route, role in PROTECTED_ROUTES.items():
        if role != "student":
            continue
        if route == "/api/v1/me/assignments":
            response_a = client.get(route, headers=auth_headers(token_a))
            response_a2 = client.get(route, headers=auth_headers(token_a2))
            response_b = client.get(route, headers=auth_headers(token_b))
            assert (
                response_a.status_code == response_a2.status_code == response_b.status_code == 200
            )
            assert [item["id"] for item in response_a.json()["items"]] == [str(assignment_a.id)]
            assert response_a2.json()["items"] == []
            assert [item["id"] for item in response_b.json()["items"]] == [str(assignment_b.id)]
            continue
        if route == "/api/v1/me/assignments/{assignment_id}":
            response_a = client.get(
                route.format(assignment_id=assignment_a.id), headers=auth_headers(token_a)
            )
            response_a2 = client.get(
                route.format(assignment_id=assignment_a.id), headers=auth_headers(token_a2)
            )
            response_b = client.get(
                route.format(assignment_id=assignment_b.id), headers=auth_headers(token_b)
            )
            assert response_a.status_code == response_b.status_code == 200
            assert response_a2.status_code == 404
            continue
        if route == "/api/v1/me/assignments/{assignment_id}/brief":
            response_a = client.get(
                route.format(assignment_id=assignment_a.id), headers=auth_headers(token_a)
            )
            response_a2 = client.get(
                route.format(assignment_id=assignment_a.id), headers=auth_headers(token_a2)
            )
            response_b = client.get(
                route.format(assignment_id=assignment_b.id), headers=auth_headers(token_b)
            )
            assert response_a.status_code == 200
            assert response_a2.status_code == response_b.status_code == 404
            continue
        if route == "/api/v1/me/assignments/{assignment_id}/submission":
            continue
        if route.endswith("/{event_id}"):
            for token in (token_a, token_a2, token_b):
                assert (
                    client.get(
                        route.format(event_id=uuid4()), headers=auth_headers(token)
                    ).status_code
                    == 404
                )
            continue
        if route.endswith("/{notification_id}/read"):
            for token in (token_a, token_a2, token_b):
                assert (
                    client.post(
                        route.format(notification_id=uuid4()), headers=auth_headers(token)
                    ).status_code
                    == 404
                )
            continue
        if route == "/api/v1/me/library/search":
            for token in (token_a, token_a2, token_b):
                assert client.get(route, headers=auth_headers(token)).status_code == 404
            continue
        if "{ticket_id}" in route:
            for token in (token_a, token_a2, token_b):
                path = route.format(ticket_id=uuid4())
                if route.endswith("/messages"):
                    result = client.post(
                        path, headers=auth_headers(token), json={"body": "Fictional reply"}
                    )
                else:
                    result = client.get(path, headers=auth_headers(token))
                assert result.status_code == 404
            continue
        if route.endswith("/{item_id}/file"):
            enrollment_id = student_portal["enrollments"]["a1-enrolled"].id
            path = route.format(id=enrollment_id, item_id=uuid4())
            for token in (token_a, token_a2, token_b):
                assert client.get(path, headers=auth_headers(token)).status_code == 404
            continue
        if "{id}" in route:
            path_a = route.replace("{id}", str(student_portal["enrollments"]["a1-enrolled"].id))
            path_a2 = route.replace("{id}", str(student_portal["enrollments"]["a2-owned"].id))
            path_b = route.replace("{id}", str(student_portal["enrollments"]["b1-owned"].id))
        else:
            path_a = path_a2 = path_b = route
        response_a = client.get(path_a, headers=auth_headers(token_a))
        response_a2 = client.get(path_a2, headers=auth_headers(token_a2))
        response_b = client.get(path_b, headers=auth_headers(token_b))
        assert response_a.status_code == 200
        assert response_a2.status_code == 200
        assert response_b.status_code == 200
        if route == "/api/v1/me":
            assert response_a.json()["registration_number"] == "A-FIC-001"
            assert response_a2.json()["registration_number"] == "A-FIC-002"
            assert response_b.json()["registration_number"] == "B-FIC-001"
        elif route == "/api/v1/me/enrollments":
            enrollment_ids = {item["id"] for item in response_a.json()["items"]}
            assert str(student_portal["enrollments"]["b1-owned"].id) not in enrollment_ids
            assert response_a.json()["items"]
        elif route == "/api/v1/me/enrollments/{id}":
            assert response_a.json()["id"] == str(student_portal["enrollments"]["a1-enrolled"].id)
            assert response_a2.json()["id"] == str(student_portal["enrollments"]["a2-owned"].id)
            assert response_b.json()["id"] == str(student_portal["enrollments"]["b1-owned"].id)
        elif route == "/api/v1/me/attendance":
            assert all(
                item["course_offering_id"] != str(student_portal["offerings"][("B", 1)].id)
                for item in response_a.json()["items"]
            )
        elif route == "/api/v1/me/attendance/{id}":
            assert response_a.json()["total"] == 12
            assert response_a2.json()["total"] == 0
            assert response_b.json()["total"] == 3
        elif route == "/api/v1/me/grades":
            for response, owned_keys in (
                (response_a, {"a1-enrolled", "a1-threshold", "a1-no-classes", "a1-completed"}),
                (response_a2, {"a2-owned"}),
                (response_b, {"b1-owned"}),
            ):
                expected_ids = {str(student_portal["enrollments"][key].id) for key in owned_keys}
                assert {item["enrollment_id"] for item in response.json()["items"]} == expected_ids
        elif route == "/api/v1/me/grades/{id}":
            for response, key in (
                (response_a, "a1-enrolled"),
                (response_a2, "a2-owned"),
                (response_b, "b1-owned"),
            ):
                assert response.json()["enrollment_id"] == str(
                    student_portal["enrollments"][key].id
                )
        elif route == "/api/v1/me/results":
            for response in (response_a, response_a2, response_b):
                assert response.json()["cgpa_including_failed"] is None
                assert response.json()["cgpa_excluding_failed"] is None
                assert response.json()["comparison"] is None
        elif route == "/api/v1/me/theme":
            assert response_a.json()["name"] == "Fictional University A"
            assert response_b.json()["name"] == "Fictional University B"
        elif route == "/api/v1/me/dashboard":
            assert response_a.json()["registration_number"] == "A-FIC-001"
            assert response_b.json()["registration_number"] == "B-FIC-001"

    for route, other_student_key, other_tenant_key in (
        ("/api/v1/me/grades/{id}", "a2-owned", "b1-owned"),
        (
            "/api/v1/me/enrollments/{id}",
            "a2-owned",
            "b1-owned",
        ),
        (
            "/api/v1/me/attendance/{id}",
            "a2-owned",
            "b1-owned",
        ),
    ):
        for key in (other_student_key, other_tenant_key):
            path = route.replace("{id}", str(student_portal["enrollments"][key].id))
            response = client.get(path, headers=auth_headers(token_a))
            assert response.status_code == 404


def test_context_rejects_missing_malformed_expired_deleted_inactive_and_suspended(db_session):
    tenant_a, tenant_b, user_a, user_a2, user_b, *_ = seed_auth_fixture(db_session)
    client = auth_client(db_session)
    login_a = login(client).json()

    cases = [
        {},
        {"Authorization": "Bearer malformed"},
    ]
    for headers in cases:
        assert client.get("/api/v1/me", headers=headers).status_code == 401

    expired = create_access_token(
        user_id=user_a.id,
        tenant_id=tenant_a.id,
        role="student",
        secret="replace-this-local-development-secret",
        expires_delta=timedelta(seconds=-1),
    )
    assert (
        client.get("/api/v1/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    )

    deleted_claim = create_access_token(
        user_id=uuid4(),
        tenant_id=tenant_a.id,
        role="student",
        secret="replace-this-local-development-secret",
    )
    assert (
        client.get("/api/v1/me", headers={"Authorization": f"Bearer {deleted_claim}"}).status_code
        == 401
    )

    user_a.is_active = False
    db_session.commit()
    assert (
        client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {login_a['access_token']}"},
        ).status_code
        == 401
    )

    user_a.is_active = True
    tenant_a.status = "suspended"
    db_session.commit()
    assert (
        client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {login_a['access_token']}"},
        ).status_code
        == 401
    )


def test_edited_tenant_claim_is_rejected(db_session):
    tenant_a, tenant_b, user_a, *_ = seed_auth_fixture(db_session)
    client = auth_client(db_session)
    edited = create_access_token(
        user_id=user_a.id,
        tenant_id=tenant_b.id,
        role="student",
        secret="replace-this-local-development-secret",
    )
    response = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {edited}"},
    )
    assert response.status_code == 401


def test_refresh_rejects_expired_suspended_and_inactive(db_session):
    tenant_a, _, user_a, *_ = seed_auth_fixture(db_session)
    client = auth_client(db_session)
    login_response = login(client)
    refresh_token = login_response.json()["refresh_token"]

    stored_model = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(refresh_token))
    )
    assert stored_model is not None

    stored_model.expires_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)
    db_session.commit()
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}).status_code
        == 401
    )
    stored_model.expires_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1)
    db_session.commit()

    tenant_a.status = "suspended"
    db_session.commit()
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}).status_code
        == 401
    )

    tenant_a.status = "active"
    user_a.is_active = False
    db_session.commit()
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}).status_code
        == 401
    )


GRADING_ROUTES = {
    "assignments": "get",
    "courses/{offering_id}/assignments": "post",
    "assignments/{id}": "get patch delete",
    "assignments/{id}/publish": "post",
    "assignments/{id}/close": "post",
    "assignments/{id}/brief": "get put delete",
    "assignments/{id}/submissions": "get",
    "assignments/{id}/submissions/{submission_id}/file": "get",
    "assignments/{id}/submissions/{submission_id}/grade": "put",
    "assignments/{id}/grades": "put",
    "assignments/{id}/grades/publish": "post",
    "assignments/{id}/grades/unpublish": "post",
    "courses/{offering_id}/assessments": "get post",
    "assessments/{id}": "delete",
    "assessments/{id}/marks": "get put",
    "assessments/{id}/preview": "get",
    "assessments/{id}/publish": "post",
    "assessments/{id}/unpublish": "post",
}
PREFIX = "/api/v1/faculty/"
PROTECTED_ROUTES.update({PREFIX + route: "faculty" for route in GRADING_ROUTES})


def test_grading_isolation(db_session):
    from test_faculty import faculty_fixture

    from app.assignments.models import Submission
    from app.grades.models import Assessment
    from app.main import app

    d = faculty_fixture(db_session)
    client = d["client"]
    auth = auth_headers(login(client, username="one").json()["access_token"])
    paths = app.openapi()["paths"]
    from app.core.repository import BaseRepository
    from app.faculty.grading_repository import GradingRepository

    repo = GradingRepository.__new__(GradingRepository)
    BaseRepository.__init__(repo, db_session, d["tenant_a"].id, Assignment)
    foreign = []
    for key in ("a1-threshold", "b1-owned", "a1-enrolled"):
        e = d["enrollments"][key]
        common = dict(tenant_id=e.tenant_id, course_offering_id=e.course_offering_id)
        now = datetime.now(UTC)
        a = Assignment(
            **common,
            title="Private",
            total_marks=20,
            availability="Open",
            starts_at=now - timedelta(days=2),
            deadline_at=now - timedelta(days=1),
        )
        exam = Assessment(**common, name="Test", category="Exam", total_marks=20, weight=10)
        db_session.add_all([a, exam])
        db_session.flush()
        sub = Submission(
            **common,
            enrollment_id=e.id,
            assignment_id=a.id,
            file_content=b"x",
            file_name="x.pdf",
            file_size=1,
        )
        db_session.add(sub)
        db_session.commit()
        if key == "a1-enrolled":
            assert client.get(f"{PREFIX}assignments/{a.id}", headers=auth).status_code == 200
            for sid, eid in foreign:
                url = f"{PREFIX}assignments/{a.id}/submissions/{sid}"
                assert client.get(url + "/file", headers=auth).status_code == 404
                assert (
                    client.put(url + "/grade", headers=auth, json={"marks": 1}).status_code == 404
                )
                response = client.put(
                    f"{PREFIX}assessments/{exam.id}/marks",
                    headers=auth,
                    json={"rows": [{"enrollment_id": eid, "marks": 1}]},
                )
                assert response.status_code == 404
            continue
        if key == "b1-owned":
            assert db_session.scalar(repo.scoped(Assignment).where(Assignment.id == a.id)) is None
        foreign.append((sub.id, str(e.id)))
        for route, methods in GRADING_ROUTES.items():
            if route == "assignments":
                continue
            path = PREFIX + route
            url = path.format(
                offering_id=e.course_offering_id,
                submission_id=sub.id,
                id=exam.id if route.startswith("assessments") else a.id,
            )
            for method in methods.split():
                assert method in paths[path]
                payload = {"marks": 1} if route.endswith("/grade") else {}
                if route.endswith("/grades"):
                    payload = {"rows": [{"submission_id": str(sub.id), "marks": 1}]}
                if route.endswith("/marks"):
                    payload = {"rows": [{"enrollment_id": str(e.id), "marks": 1}]}
                if route.startswith("courses"):
                    payload = (
                        {"name": "Test", "category": "Exam", "total_marks": 10, "weight": 1}
                        if route.endswith("assessments")
                        else {
                            "title": "Test",
                            "assignment_type": "quiz",
                            "total_marks": 10,
                            "starts_at": now.isoformat(),
                            "deadline_at": (now + timedelta(days=1)).isoformat(),
                        }
                    )
                kwargs = {"json": payload} if method in ("post", "put", "patch") else {}
                if method == "put" and route.endswith("/brief"):
                    kwargs = {"files": {"file": ("test.pdf", b"x")}}
                assert client.request(method, url, headers=auth, **kwargs).status_code == 404, path
