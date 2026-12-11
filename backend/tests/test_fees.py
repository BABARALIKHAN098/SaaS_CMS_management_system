from datetime import date

from test_student_endpoints import build_student_portal, headers

from app.fees.models import LedgerEntry


def test_ledger_preserves_exact_balances_with_filters_and_pages(db_session):
    fixture = build_student_portal(db_session)
    owned = fixture["enrollments"]["a1-enrolled"]
    same_tenant = fixture["enrollments"]["a2-owned"]
    other_tenant = fixture["enrollments"]["b1-owned"]
    for enrollment, day, label, debit, credit in (
        (owned, 1, "Opening balance", 12345, 0),
        (owned, 2, "Credit", 0, 1234),
        (owned, 3, "Tuition", 1, 0),
        (same_tenant, 2, "Other student", 98765, 0),
        (other_tenant, 2, "Other campus", 76543, 0),
    ):
        db_session.add(
            LedgerEntry(
                tenant_id=enrollment.tenant_id,
                student_id=enrollment.student_id,
                entry_date=date(2026, 1, day),
                description=label,
                debit_minor=debit,
                credit_minor=credit,
            )
        )
    db_session.commit()
    client = fixture["client"]
    auth = headers(fixture["token_a"])
    summary = client.get("/api/v1/me/fees/summary", headers=auth)
    assert summary.json() == {
        "balance_minor": "11112",
        "currency": "PKR",
        "latest_entry_date": "2026-01-03",
    }
    for page, label, balance in ((1, "Tuition", "11112"), (2, "Credit", "11111")):
        response = client.get(
            "/api/v1/me/fees/ledger",
            params={"start": "2026-01-02", "end": "2026-01-03", "page": page, "page_size": 1},
            headers=auth,
        )
        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 2
        assert body["items"][0]["description"] == label
        assert body["items"][0]["balance_minor"] == balance
    assert client.get("/api/v1/me/fees/ledger?page_size=101", headers=auth).status_code == 422
    for token, label in (("token_a2", "Other student"), ("token_b", "Other campus")):
        response = client.get("/api/v1/me/fees/ledger", headers=headers(fixture[token]))
        assert [item["description"] for item in response.json()["items"]] == [label]


def test_empty_ledger(db_session):
    fixture = build_student_portal(db_session)
    client = fixture["client"]
    auth = headers(fixture["token_a"])
    assert client.get("/api/v1/me/fees/summary", headers=auth).json() == {
        "balance_minor": "0",
        "currency": "PKR",
        "latest_entry_date": None,
    }
    assert client.get("/api/v1/me/fees/ledger", headers=auth).json()["items"] == []
