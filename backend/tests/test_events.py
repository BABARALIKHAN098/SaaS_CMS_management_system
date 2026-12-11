from datetime import UTC, datetime, timedelta

from test_student_endpoints import build_student_portal, headers

from app.events.models import Announcement, CampusEvent, Notification


def test_events_notices_and_inbox_are_scoped(db_session):
    fixture = build_student_portal(db_session)
    owned = fixture["enrollments"]["a1-enrolled"]
    peer = fixture["enrollments"]["a2-owned"]
    foreign = fixture["enrollments"]["b1-owned"]
    now = datetime.now(UTC)
    events = [
        CampusEvent(
            tenant_id=enrollment.tenant_id,
            title=title,
            starts_at=now + timedelta(hours=delta),
            ends_at=now + timedelta(hours=delta + 1),
            status="published",
        )
        for enrollment, title, delta in (
            (owned, "Upcoming A", 2),
            (owned, "Past A", -2),
            (foreign, "Upcoming B", 2),
        )
    ]
    notices = [
        Announcement(
            tenant_id=enrollment.tenant_id,
            course_offering_id=course,
            title=title,
            body="<script>fictional text</script>",
            published_at=now - timedelta(days=2),
            expires_at=expires,
            pinned=pinned,
        )
        for enrollment, course, title, expires, pinned in (
            (owned, None, "General A", None, False),
            (owned, fixture["offerings"][("A", 3)].id, "Pinned course", None, True),
            (owned, None, "Expired A", now - timedelta(days=1), False),
            (foreign, None, "General B", None, False),
        )
    ]
    notifications = [
        Notification(
            tenant_id=enrollment.tenant_id,
            student_id=enrollment.student_id,
            kind="campus",
            title=title,
            message="Fictional notification",
        )
        for enrollment, title in ((owned, "Owned"), (peer, "Peer"), (foreign, "Foreign"))
    ]
    db_session.add_all([*events, *notices, *notifications])
    db_session.commit()

    client = fixture["client"]
    auth = headers(fixture["token_a"])
    response = client.get("/api/v1/me/events", headers=auth)
    assert [item["title"] for item in response.json()["items"]] == ["Upcoming A"]
    assert [
        item["title"]
        for item in client.get("/api/v1/me/events?period=past", headers=auth).json()["items"]
    ] == ["Past A"]
    assert client.get(f"/api/v1/me/events/{events[0].id}", headers=auth).status_code == 200
    assert client.get(f"/api/v1/me/events/{events[2].id}", headers=auth).status_code == 404

    response = client.get("/api/v1/me/announcements", headers=auth)
    assert [item["title"] for item in response.json()["items"]] == ["Pinned course", "General A"]
    response = client.get("/api/v1/me/announcements", headers=headers(fixture["token_a2"]))
    assert [item["title"] for item in response.json()["items"]] == ["General A"]

    inbox = client.get("/api/v1/me/notifications", headers=auth).json()
    assert inbox["unread_count"] == 1
    assert [item["title"] for item in inbox["items"]] == ["Owned"]
    for item in notifications[1:]:
        assert (
            client.post(f"/api/v1/me/notifications/{item.id}/read", headers=auth).status_code == 404
        )

    url = f"/api/v1/me/notifications/{notifications[0].id}/read"
    marked = client.post(url, headers=auth)
    assert marked.status_code == 200
    assert marked.json()["read_at"]
    assert client.post(url, headers=auth).json()["read_at"] == marked.json()["read_at"]
    assert client.get("/api/v1/me/notifications", headers=auth).json()["unread_count"] == 0
