from datetime import date

from test_student_endpoints import build_student_portal, headers

from app.student_features.models import AcademicCalendarEvent


def test_calendar_filters_dates_and_tenants(db_session):
    fixture = build_student_portal(db_session)
    db_session.add_all(
        [
            AcademicCalendarEvent(
                tenant_id=fixture["tenant_a"].id,
                title="Registration",
                category="registration",
                starts_on=date(2026, 1, 3),
                ends_on=date(2026, 1, 10),
            ),
            AcademicCalendarEvent(
                tenant_id=fixture["tenant_b"].id,
                title="Other campus",
                category="holiday",
                starts_on=date(2026, 1, 9),
                ends_on=date(2026, 1, 9),
            ),
        ]
    )
    db_session.commit()
    client = fixture["client"]
    auth = headers(fixture["token_a"])
    url = "/api/v1/me/calendar"
    result = client.get(url, params={"start": "2026-01-09", "end": "2026-01-15"}, headers=auth)
    assert [entry["title"] for entry in result.json()["items"]] == ["Registration"]
    result = client.get(url, params={"start": "2026-02-01"}, headers=auth)
    assert result.json()["items"] == []


def test_theme_preference_changes_only_current_student(db_session):
    fixture = build_student_portal(db_session)
    client = fixture["client"]
    auth = headers(fixture["token_a"])
    url = "/api/v1/me/preferences"
    assert client.get(url, headers=auth).json() == {"color_mode": None}
    assert client.put(url, headers=auth, json={"color_mode": "dark"}).json() == {
        "color_mode": "dark"
    }
    assert client.get(url, headers=auth).json() == {"color_mode": "dark"}
    for key in ("token_a2", "token_b"):
        assert client.get(url, headers=headers(fixture[key])).json() == {"color_mode": None}
    for payload in (
        {"color_mode": "unknown"},
        {"color_mode": "light", "registration_number": "INVALID"},
        {"color_mode": "light", "student_id": str(fixture["enrollments"]["a2-owned"].student_id)},
    ):
        assert client.put(url, headers=auth, json=payload).status_code == 422
    assert client.get(url, headers=auth).json() == {"color_mode": "dark"}
