from test_student_endpoints import build_student_portal, headers

from app.services.models import HelpTicket, LibraryItem, TenantModule


def test_ticket_can_be_created_and_replied_to_only_by_its_owner(db_session):
    fixture = build_student_portal(db_session)
    client = fixture["client"]
    auth = headers(fixture["token_a"])
    route = "/api/v1/me/help-desk/tickets"
    payload = {
        "category": "Academic",
        "subject": "Registration question",
        "description": "Test ticket",
    }
    response = client.post(route, headers=auth, json=payload)
    assert response.status_code == 201
    ticket_id = response.json()["id"]
    assert [item["id"] for item in client.get(route, headers=auth).json()["items"]] == [ticket_id]
    for token in ("token_a2", "token_b"):
        assert (
            client.get(f"{route}/{ticket_id}", headers=headers(fixture[token])).status_code == 404
        )
        assert (
            client.post(
                f"{route}/{ticket_id}/messages",
                headers=headers(fixture[token]),
                json={"body": "Other"},
            ).status_code
            == 404
        )
    assert (
        client.post(
            f"{route}/{ticket_id}/messages", headers=auth, json={"body": "A follow-up"}
        ).status_code
        == 201
    )
    assert (
        client.get(f"{route}/{ticket_id}", headers=auth).json()["messages"][0]["body"]
        == "A follow-up"
    )
    ticket = db_session.query(HelpTicket).one()
    ticket.status = "closed"
    db_session.commit()
    assert (
        client.post(
            f"{route}/{ticket_id}/messages", headers=auth, json={"body": "Closed"}
        ).status_code
        == 409
    )
    assert (
        client.post(route, headers=auth, json={**payload, "subject": "a" * 161}).status_code == 422
    )
    for _ in range(4):
        assert client.post(route, headers=auth, json=payload).status_code == 201
    assert client.post(route, headers=auth, json=payload).status_code == 429


def test_library_is_tenant_scoped_literal_and_optional(db_session):
    fixture = build_student_portal(db_session)
    tenant_a = fixture["tenant_a"]
    tenant_b = fixture["tenant_b"]
    db_session.add_all(
        [
            TenantModule(tenant_id=tenant_a.id, module="library"),
            LibraryItem(tenant_id=tenant_a.id, title="A% handbook", author="Fictional author"),
            LibraryItem(tenant_id=tenant_a.id, title="Applied science", author="Fictional author"),
            LibraryItem(tenant_id=tenant_b.id, title="A% foreign", author="Fictional author"),
        ]
    )
    db_session.commit()
    client = fixture["client"]
    url = "/api/v1/me/library/search"
    auth = headers(fixture["token_a"])
    assert client.get("/api/v1/me/modules", headers=auth).json() == {"enabled": ["library"]}
    result = client.get(url, params={"q": "a%"}, headers=auth)
    assert [item["title"] for item in result.json()["items"]] == ["A% handbook"]
    assert (
        client.get(url, params={"q": "a"}, headers=headers(fixture["token_b"])).status_code == 404
    )
