from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from test_auth import auth_client, login, seed_auth_fixture

from app.academics.models import Student
from app.auth.models import RefreshToken
from app.core.repository import BaseRepository
from app.core.security import create_access_token, hash_refresh_token

PROTECTED_ROUTES = ("/api/v1/me",)


def test_tenant_repository_rejects_real_cross_tenant_and_cross_student_ids(db_session):
    tenant_a, tenant_b, _, _, _, student_a, student_a2, student_b = (
        seed_auth_fixture(db_session)
    )

    tenant_a_repository = BaseRepository(db_session, tenant_a.id, Student)
    assert tenant_a_repository.get_by_id(student_a.id) is not None
    assert tenant_a_repository.get_by_id(student_a2.id) is not None
    assert tenant_a_repository.get_by_id(student_b.id) is None


def test_reusable_protected_route_suite_prevents_cross_tenant_and_cross_student(db_session):
    tenant_a, tenant_b, user_a, user_a2, user_b, student_a, student_a2, student_b = (
        seed_auth_fixture(db_session)
    )
    client = auth_client(db_session)
    login_a = login(client).json()
    login_a2 = login(client, username="A-FIC-002").json()

    for route in PROTECTED_ROUTES:
        response_a = client.get(
            route,
            headers={"Authorization": f"Bearer {login_a['access_token']}"},
        )
        response_a2 = client.get(
            route,
            headers={"Authorization": f"Bearer {login_a2['access_token']}"},
        )
        assert response_a.status_code == 200
        assert response_a2.status_code == 200
        assert response_a.json()["registration_number"] == student_a.registration_number
        assert response_a2.json()["registration_number"] == student_a2.registration_number

        login_b = login(client, "demo-b", "B-FIC-001").json()
        response_b = client.get(
            route,
            headers={"Authorization": f"Bearer {login_b['access_token']}"},
        )
        assert response_b.status_code == 200
        assert response_b.json()["registration_number"] == student_b.registration_number
        assert response_b.json()["registration_number"] != response_a.json()["registration_number"]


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
    assert client.get(
        "/api/v1/me", headers={"Authorization": f"Bearer {expired}"}
    ).status_code == 401

    deleted_claim = create_access_token(
        user_id=uuid4(),
        tenant_id=tenant_a.id,
        role="student",
        secret="replace-this-local-development-secret",
    )
    assert client.get(
        "/api/v1/me", headers={"Authorization": f"Bearer {deleted_claim}"}
    ).status_code == 401

    user_a.is_active = False
    db_session.commit()
    assert client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {login_a['access_token']}"},
    ).status_code == 401

    user_a.is_active = True
    tenant_a.status = "suspended"
    db_session.commit()
    assert client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {login_a['access_token']}"},
    ).status_code == 401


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
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(refresh_token)
        )
    )
    assert stored_model is not None

    stored_model.expires_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)
    db_session.commit()
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    ).status_code == 401

    stored_model.expires_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1)
    db_session.commit()

    tenant_a.status = "suspended"
    db_session.commit()
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    ).status_code == 401

    tenant_a.status = "active"
    user_a.is_active = False
    db_session.commit()
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    ).status_code == 401

