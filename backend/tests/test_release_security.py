import logging
import re
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_auth import auth_client, login, seed_auth_fixture
from test_isolation import PROTECTED_ROUTES

from app.core.config import Settings, settings
from app.main import app, request_security

PUBLIC_ROUTES = {
    "/api/v1/health",
    "/api/v1/health/ready",
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/auth/logout",
    "/api/v1/public/tenants/{tenant_slug}/branding",
}
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def canonical(route: str) -> str:
    return re.sub(r"\{[^{}]+\}", "{}", route)


def test_every_api_route_has_an_explicit_access_classification():
    expected = {canonical(route) for route in tuple(PROTECTED_ROUTES) + tuple(PUBLIC_ROUTES)}
    observed = {canonical(route) for route in app.openapi()["paths"]}
    assert observed == expected


def test_protected_operations_require_a_verified_session():
    client = TestClient(app)
    protected = {canonical(route) for route in PROTECTED_ROUTES}
    for route, operations in app.openapi()["paths"].items():
        if canonical(route) not in protected:
            continue
        path = re.sub(r"\{[^{}]+\}", str(uuid4()), route)
        for method in HTTP_METHODS.intersection(operations):
            response = client.request(method, path)
            assert response.status_code == 401, (method, route)
            assert response.headers["cache-control"] == "no-store"


def test_production_settings_reject_placeholder_and_wildcard():
    for secret in ("short", "replace-this-local-development-secret"):
        with pytest.raises(ValidationError, match="SECRET_KEY"):
            Settings(app_environment="production", secret_key=secret)
    with pytest.raises(ValidationError, match="ALLOWED_ORIGINS"):
        Settings(app_environment="production", secret_key="f" * 40, allowed_origins="*")


def test_production_headers_and_origin_allowlist(monkeypatch):
    monkeypatch.setattr(settings, "app_environment", "production")
    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert response.headers["strict-transport-security"].startswith("max-age=")
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    for origin, code in (("http://localhost:3000", 200), ("https://foreign.invalid", 400)):
        response = client.options(
            "/api/v1/me",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )
        assert response.status_code == code
        if code == 200:
            assert response.headers["access-control-allow-origin"] == origin
        else:
            assert "access-control-allow-origin" not in response.headers


def test_request_logs_and_unhandled_errors_redact_input(caplog, monkeypatch):
    application = FastAPI()
    application.middleware("http")(request_security)

    @application.get("/probe/{value}")
    def probe(value: str):
        raise RuntimeError(value)

    application_logger = logging.getLogger("app.main")
    monkeypatch.setattr(application_logger, "disabled", False)
    application_logger.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger=application_logger.name):
            response = TestClient(application).get(
                "/probe/private-value?private-query=yes",
                headers={"Authorization": "Bearer private-token"},
            )
    finally:
        application_logger.removeHandler(caplog.handler)
    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert response.headers["x-content-type-options"] == "nosniff"
    for private in ("private-value", "private-query", "private-token", "Traceback"):
        assert private not in caplog.text
        assert private not in response.text
    assert "/probe/{value}" in caplog.text


def test_readiness_checks_database(db_session):
    application = TestClient(app)
    from app.core.database import get_db

    app.dependency_overrides[get_db] = lambda: db_session
    try:
        assert application.get("/api/v1/health/ready").json() == {"status": "ready"}
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_production_login_rate_limit(db_session, monkeypatch):
    monkeypatch.setattr(settings, "app_environment", "production")
    monkeypatch.setattr(settings, "rate_limit_attempts", 2)
    seed_auth_fixture(db_session)
    client = auth_client(db_session)
    for _ in range(2):
        assert login(client, password="fictional invalid password").status_code == 401
    response = login(client, password="fictional invalid password")
    assert response.status_code == 429
    assert response.headers["cache-control"] == "no-store"
