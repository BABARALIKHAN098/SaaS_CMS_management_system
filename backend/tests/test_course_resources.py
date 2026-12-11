from datetime import UTC, datetime
from io import BytesIO

from pypdf import PdfWriter
from test_student_endpoints import build_student_portal, headers

from app.academics.models import Enrollment
from app.course_resources.models import CourseMaterial, CourseSyllabus, OnlineSession


def test_course_resources_require_active_enrollment_in_the_offering(db_session):
    fixture = build_student_portal(db_session)
    own = fixture["enrollments"]["a1-no-classes"]
    other = fixture["enrollments"]["a2-owned"]
    foreign = fixture["enrollments"]["b1-owned"]
    dropped = fixture["enrollments"]["a1-dropped"]
    pdf = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.write(pdf)
    material = CourseMaterial(
        tenant_id=own.tenant_id,
        course_offering_id=own.course_offering_id,
        kind="pdf",
        title="Study guide",
        file_name="guide.pdf",
        file_content=pdf.getvalue(),
    )
    db_session.add_all(
        [
            material,
            CourseSyllabus(
                tenant_id=own.tenant_id,
                course_offering_id=own.course_offering_id,
                overview="Course overview",
                outcomes="Learn the fundamentals",
                grading="Coursework",
            ),
            OnlineSession(
                tenant_id=own.tenant_id,
                course_offering_id=own.course_offering_id,
                title="Class session",
                starts_at=datetime.now(UTC),
                url="https://example.invalid/meeting",
            ),
        ]
    )
    db_session.commit()
    client = fixture["client"]
    base = "/api/v1/me/enrollments"
    auth = headers(fixture["token_a"])
    for module in ("syllabus", "contents", "online-classes"):
        assert client.get(f"{base}/{own.id}/{module}", headers=auth).status_code == 200
        for blocked in (other, foreign, dropped):
            assert client.get(f"{base}/{blocked.id}/{module}", headers=auth).status_code == 404
        assert (
            client.get(
                f"{base}/{own.id}/{module}", headers=headers(fixture["token_a2"])
            ).status_code
            == 404
        )
    response = client.get(f"{base}/{own.id}/contents/{material.id}/file", headers=auth)
    assert response.content == pdf.getvalue()
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("attachment;")
    assert response.headers["cache-control"] == "no-store"
    assert (
        client.get(
            f"{base}/{other.id}/contents/{material.id}/file", headers=headers(fixture["token_a2"])
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"{base}/{own.id}/contents/{material.id}/file", headers=headers(fixture["token_b"])
        ).status_code
        == 404
    )

    newly_enrolled = Enrollment(
        tenant_id=own.tenant_id,
        student_id=other.student_id,
        course_offering_id=own.course_offering_id,
        status="enrolled",
        enrolled_at=datetime.now(UTC),
    )
    db_session.add(newly_enrolled)
    db_session.commit()
    shared = client.get(
        f"{base}/{newly_enrolled.id}/contents/{material.id}/file",
        headers=headers(fixture["token_a2"]),
    )
    assert shared.status_code == 200
    assert shared.content == pdf.getvalue()
