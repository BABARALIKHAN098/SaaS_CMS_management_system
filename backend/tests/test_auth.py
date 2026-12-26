from datetime import datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.academics.models import Program, Student, Term
from app.auth.models import AuditLog, RefreshToken, User
from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.tenants.models import Tenant


def seed_auth_fixture(db_session):
    tenant_a = Tenant(
        id=uuid4(),
        name="Fictional University A",
        slug="demo-a",
        primary_color="#2563EB",
    )
    tenant_b = Tenant(
        id=uuid4(),
        name="Fictional University B",
        slug="demo-b",
        primary_color="#16A34A",
    )
    db_session.add_all([tenant_a, tenant_b])
    db_session.flush()

    program_a = Program(
        tenant_id=tenant_a.id,
        name="Fictional Program",
        code="FIC-A",
        department_name="Fictional Department",
        total_terms=8,
    )
    program_b = Program(
        tenant_id=tenant_b.id,
        name="Fictional Program",
        code="FIC-B",
        department_name="Fictional Department",
        total_terms=8,
    )
    db_session.add_all([program_a, program_b])
    db_session.flush()

    term_a = Term(
        tenant_id=tenant_a.id,
        name="Fictional Term A",
        start_date=datetime(2026, 1, 1).date(),
        end_date=datetime(2026, 6, 1).date(),
        is_current=True,
    )
    term_b = Term(
        tenant_id=tenant_b.id,
        name="Fictional Term B",
        start_date=datetime(2026, 1, 1).date(),
        end_date=datetime(2026, 6, 1).date(),
        is_current=True,
    )
    db_session.add_all([term_a, term_b])
    db_session.flush()

    user_a = User(
        tenant_id=tenant_a.id,
        username="A-FIC-001",
        password_hash=hash_password("throwaway-password"),
        role="student",
        is_active=True,
    )
    user_a2 = User(
        tenant_id=tenant_a.id,
        username="A-FIC-002",
        password_hash=hash_password("throwaway-password"),
        role="student",
        is_active=True,
    )
    user_b = User(
        tenant_id=tenant_b.id,
        username="B-FIC-001",
        password_hash=hash_password("throwaway-password"),
        role="student",
        is_active=True,
    )
    db_session.add_all([user_a, user_a2, user_b])
    db_session.flush()

    student_a = Student(
        tenant_id=tenant_a.id,
        user_id=user_a.id,
        registration_number="A-FIC-001",
        full_name="Fictional Student A01",
        email="student-a1@example.invalid",
        program_id=program_a.id,
        current_term_id=term_a.id,
    )
    student_a2 = Student(
        tenant_id=tenant_a.id,
        user_id=user_a2.id,
        registration_number="A-FIC-002",
        full_name="Fictional Student A02",
        email="student-a2@example.invalid",
        program_id=program_a.id,
        current_term_id=term_a.id,
    )
    student_b = Student(
        tenant_id=tenant_b.id,
        user_id=user_b.id,
        registration_number="B-FIC-001",
        full_name="Fictional Student B01",
        email="student-b1@example.invalid",
        program_id=program_b.id,
        current_term_id=term_b.id,
    )
    db_session.add_all([student_a, student_a2, student_b])
    db_session.commit()
    return tenant_a, tenant_b, user_a, user_a2, user_b, student_a, student_a2, student_b


def auth_client(db_session):
    def override_db():
        yield db_session

    from app.auth.router import _rate_windows

    _rate_windows.clear()
    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


def login(client, tenant_slug="demo-a", username="A-FIC-001", password="throwaway-password"):
    return client.post(
        "/api/v1/auth/login",
        json={"tenant_slug": tenant_slug, "username": username, "password": password},
    )


def test_login_success_updates_profile_and_audit(db_session):
    tenant_a, _, user_a, *_ = seed_auth_fixture(db_session)
    client = auth_client(db_session)

    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["profile"] == {
        "role": "student",
        "full_name": "Fictional Student A01",
        "registration_number": "A-FIC-001",
        "tenant_name": "Fictional University A",
    }
    db_session.refresh(user_a)
    assert user_a.last_login_at is not None
    audit = db_session.scalars(
        select(AuditLog).where(AuditLog.action == "login_success")
    ).first()
    assert audit is not None
    assert audit.tenant_id == tenant_a.id


def test_login_failures_share_generic_response(db_session):
    seed_auth_fixture(db_session)
    client = auth_client(db_session)

    cases = [
        {"tenant_slug": "demo-a", "username": "A-FIC-001", "password": "wrong"},
        {"tenant_slug": "demo-a", "username": "UNKNOWN", "password": "wrong"},
        {"tenant_slug": "unknown", "username": "A-FIC-001", "password": "wrong"},
    ]
    for payload in cases:
        response = client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401
        assert response.json()["message"] == "Invalid credentials"
        assert response.json()["code"] == "invalid_credentials"


def test_suspended_and_inactive_login_are_generic(db_session):
    tenant_a, tenant_b, user_a, _, user_b, *_ = seed_auth_fixture(db_session)
    tenant_a.status = "suspended"
    user_b.is_active = False
    db_session.commit()
    client = auth_client(db_session)

    assert login(client).json()["message"] == "Invalid credentials"
    assert login(client, "demo-b", "B-FIC-001").json()["message"] == "Invalid credentials"


def test_account_lockout_after_ten_failures(db_session):
    seed_auth_fixture(db_session)
    client = auth_client(db_session)
    from app.auth.router import _rate_windows

    for attempt in range(10):
        if attempt in (5,):
            _rate_windows.clear()
        response = login(client, password="wrong")
        assert response.status_code == 401

    locked = db_session.scalars(
        select(User).where(User.username == "A-FIC-001")
    ).first()
    assert locked is not None
    assert locked.failed_login_count == 10
    assert locked.locked_until is not None
    _rate_windows.clear()
    assert login(client).status_code == 401


def test_login_rate_limit(db_session):
    seed_auth_fixture(db_session)
    client = auth_client(db_session)

    for _ in range(5):
        assert login(client, password="wrong").status_code == 401

    response = login(client, password="wrong")
    assert response.status_code == 429
    assert response.json()["code"] == "rate_limited"


def test_refresh_rotation_reuse_and_logout(db_session):
    _, _, _, _, _, *_ = seed_auth_fixture(db_session)
    client = auth_client(db_session)
    login_response = login(client)
    tokens = login_response.json()

    refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh.status_code == 200
    rotated = refresh.json()
    assert rotated["access_token"] != tokens["access_token"]
    assert rotated["refresh_token"] != tokens["refresh_token"]

    reuse = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert reuse.status_code == 401
    active_tokens = db_session.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == db_session.scalars(
                select(User).where(User.username == "A-FIC-001")
            ).first().id,
            RefreshToken.revoked_at.is_(None),
        )
    ).all()
    assert active_tokens == []

    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": rotated["refresh_token"]},
    )
    assert logout.status_code == 200


def test_context_me_cross_tenant_and_cross_student(db_session):
    tenant_a, tenant_b, _, _, _, student_a, student_a2, student_b = seed_auth_fixture(db_session)
    tenant_a.timezone = "America/Chicago"
    student_a.phone = "+1-555-0101"
    db_session.commit()
    client = auth_client(db_session)
    login_a = login(client).json()

    me = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {login_a['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["full_name"] == student_a.full_name
    assert me.json()["registration_number"] == student_a.registration_number
    assert me.json() == {
        "full_name": "Fictional Student A01",
        "registration_number": "A-FIC-001",
        "email": "student-a1@example.invalid",
        "phone": "+1-555-0101",
        "program_name": "Fictional Program",
        "department_name": "Fictional Department",
        "current_term_name": "Fictional Term A",
        "status": "active",
        "timezone": "America/Chicago",
    }
    assert "date_of_birth" not in me.json()

    login_b = login(client, "demo-b", "B-FIC-001").json()
    me_b = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {login_b['access_token']}"},
    )
    assert me_b.status_code == 200
    assert me_b.json()["registration_number"] == student_b.registration_number

    me_without_token = client.get("/api/v1/me")
    assert me_without_token.status_code == 401
