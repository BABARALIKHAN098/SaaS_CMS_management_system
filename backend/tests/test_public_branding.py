from test_auth import auth_client, seed_auth_fixture


def test_public_tenant_branding_returns_exact_public_fields(db_session):
    tenant_a, _, *_ = seed_auth_fixture(db_session)
    tenant_a.logo_url = "https://example.invalid/demo-a-logo.png"
    tenant_a.login_background_url = "https://example.invalid/demo-a-background.jpg"
    db_session.commit()
    client = auth_client(db_session)

    response = client.get("/api/v1/public/tenants/demo-a/branding")

    assert response.status_code == 200
    assert response.json() == {
        "name": "Fictional University A",
        "logo_url": "https://example.invalid/demo-a-logo.png",
        "primary_color": "#2563EB",
        "login_background_url": "https://example.invalid/demo-a-background.jpg",
    }
    assert set(response.json()) == {
        "name",
        "logo_url",
        "primary_color",
        "login_background_url",
    }


def test_public_tenant_branding_hides_unknown_and_suspended_tenants(db_session):
    tenant_a, *_ = seed_auth_fixture(db_session)
    client = auth_client(db_session)

    unknown = client.get("/api/v1/public/tenants/unknown/branding")
    tenant_a.status = "suspended"
    db_session.commit()
    suspended = client.get("/api/v1/public/tenants/demo-a/branding")

    assert unknown.status_code == 404
    assert suspended.status_code == 404
    assert (unknown.json()["code"], unknown.json()["message"]) == (
        suspended.json()["code"],
        suspended.json()["message"],
    )
