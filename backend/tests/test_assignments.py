from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pypdf import PdfWriter
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from test_student_endpoints import build_student_portal, headers

from app.academics.models import Enrollment
from app.assignments.models import Assignment, Submission
from app.assignments.repository import AssignmentRepository
from app.auth.models import AuditLog
from app.main import app


@pytest.fixture
def assignments_portal(db_session):
    portal = build_student_portal(db_session)
    tenant = portal["tenant_a"]
    offering = portal["offerings"][("A", 1)]
    start = datetime(2026, 4, 1, tzinfo=UTC)
    deadline = datetime(2026, 4, 30, 12, tzinfo=UTC)
    assignment = Assignment(
        tenant_id=tenant.id,
        course_offering_id=offering.id,
        title="Fictional research brief",
        description="Submit a short fictional case analysis.",
        total_marks=25,
        starts_at=start,
        deadline_at=deadline,
        availability="Available to enrolled students",
    )
    db_session.add(assignment)
    db_session.flush()
    extra = Assignment(
        tenant_id=tenant.id,
        course_offering_id=offering.id,
        title="Fictional data exercise",
        description="Use the provided fictional data.",
        total_marks=10,
        starts_at=start,
        deadline_at=deadline,
        availability="Available to enrolled students",
    )
    db_session.add(extra)
    db_session.commit()
    return {**portal, "assignment": assignment, "extra_assignment": extra}


def pdf_bytes(*, encrypted=False, active_content=None):
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    if active_content:
        from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

        if active_content == "javascript":
            writer._root_object[NameObject("/OpenAction")] = DictionaryObject(
                {
                    NameObject("/S"): NameObject("/JavaScript"),
                    NameObject("/JS"): TextStringObject("app.alert('blocked')"),
                }
            )
        elif active_content == "launch":
            writer._root_object[NameObject("/OpenAction")] = DictionaryObject(
                {NameObject("/S"): NameObject("/Launch")}
            )
        elif active_content == "embedded_files":
            writer._root_object[NameObject("/Names")] = DictionaryObject(
                {NameObject("/EmbeddedFiles"): ArrayObject()}
            )
    import io

    output = io.BytesIO()
    writer.write(output)
    if encrypted:
        encrypted_writer = PdfWriter()
        encrypted_writer.append(io.BytesIO(output.getvalue()))
        encrypted_writer.encrypt("fictional-password")
        output = io.BytesIO()
        encrypted_writer.write(output)
    return output.getvalue()


def freeze_clock(portal, instant):
    from app.assignments.clock import get_clock

    app.dependency_overrides[get_clock] = lambda: lambda: instant


def test_assignment_list_and_detail_are_scoped_and_compute_status(assignments_portal):
    portal = assignments_portal
    client = portal["client"]
    freeze_clock(portal, datetime(2026, 4, 30, 11, 59, 59, tzinfo=UTC))
    response = client.get("/api/v1/me/assignments", headers=headers(portal["token_a"]))
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 2
    assert body["items"][0]["status"] == "pending"
    assert body["items"][0]["course_code"] == "FIC001"
    own_item = next(item for item in body["items"] if item["id"] == str(portal["assignment"].id))
    assert own_item["total_marks"] == 25
    assert own_item["days_left"] == 1
    detail = client.get(
        f"/api/v1/me/assignments/{portal['assignment'].id}",
        headers=headers(portal["token_a"]),
    )
    assert detail.status_code == 200
    assert detail.json()["id"] == str(portal["assignment"].id)

    freeze_clock(portal, datetime(2026, 4, 30, 12, tzinfo=UTC))
    expired = client.get(
        f"/api/v1/me/assignments/{portal['assignment'].id}",
        headers=headers(portal["token_a"]),
    )
    assert expired.status_code == 200
    assert expired.json()["status"] == "expired"

    for foreign_id in (
        portal["enrollments"]["a2-owned"].id,
        portal["enrollments"]["b1-owned"].id,
        uuid4(),
    ):
        missing = client.get(
            f"/api/v1/me/assignments/{foreign_id}",
            headers=headers(portal["token_a"]),
        )
        assert missing.status_code == 404


def test_upload_requires_enrollment_open_deadline_and_pdf(assignments_portal):
    portal = assignments_portal
    client = portal["client"]
    assignment_id = portal["assignment"].id
    freeze_clock(portal, datetime(2026, 3, 31, 23, 59, 59, tzinfo=UTC))
    before_open = client.post(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("early.pdf", pdf_bytes(), "application/pdf")},
    )
    assert before_open.status_code == 409

    freeze_clock(portal, datetime(2026, 4, 30, 11, 59, 59, tzinfo=UTC))
    upload = client.post(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("deceptive.txt", pdf_bytes(), "text/plain")},
    )
    assert upload.status_code == 201
    assert upload.json()["status"] == "submitted"
    assert upload.json()["file_name"] == "deceptive.txt"
    saved = portal["db_session"].scalar(
        select(Submission).where(Submission.assignment_id == assignment_id)
    )
    assert saved is not None
    assert saved.file_content.startswith(b"%PDF-")
    assert "submission_text" not in Submission.__table__.columns
    assert client.delete(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a2"]),
    ).status_code == 404
    own_detail = client.get(
        f"/api/v1/me/assignments/{assignment_id}",
        headers=headers(portal["token_a"]),
    )
    other_student_detail = client.get(
        f"/api/v1/me/assignments/{assignment_id}",
        headers=headers(portal["token_a2"]),
    )
    assert own_detail.json()["status"] == "submitted"
    assert other_student_detail.json()["status"] == "pending"
    assert other_student_detail.json()["submission_file_name"] is None

    duplicate = client.post(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("second.pdf", pdf_bytes(), "application/pdf")},
    )
    assert duplicate.status_code == 409

    freeze_clock(portal, datetime(2026, 4, 30, 12, tzinfo=UTC))
    closed = client.post(
        f"/api/v1/me/assignments/{portal['extra_assignment'].id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("valid.pdf", pdf_bytes(), "application/pdf")},
    )
    assert closed.status_code == 409

    freeze_clock(portal, datetime(2026, 4, 30, 11, 59, 59, tzinfo=UTC))
    invalid = client.post(
        f"/api/v1/me/assignments/{portal['extra_assignment'].id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
    )
    assert invalid.status_code == 422


@pytest.mark.parametrize(
    "content",
    [
        b"%PDF-1.7\ntruncated",
        pdf_bytes(encrypted=True),
        pdf_bytes(active_content="javascript"),
        pdf_bytes(active_content="launch"),
        pdf_bytes(active_content="embedded_files"),
    ],
)
def test_upload_rejects_malformed_encrypted_and_active_pdf(assignments_portal, content):
    portal = assignments_portal
    freeze_clock(portal, datetime(2026, 4, 30, 11, 59, 59, tzinfo=UTC))
    response = portal["client"].post(
        f"/api/v1/me/assignments/{portal['assignment'].id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("payload.pdf", content, "application/pdf")},
    )
    assert response.status_code == 422
    assert portal["db_session"].scalar(select(Submission)) is None


def test_delete_is_hard_and_audited_but_not_after_deadline_or_when_graded(assignments_portal):
    portal = assignments_portal
    client = portal["client"]
    freeze_clock(portal, datetime(2026, 4, 30, 11, 59, 59, tzinfo=UTC))
    assignment_id = portal["assignment"].id
    assert client.post(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("work.pdf", pdf_bytes(), "application/pdf")},
    ).status_code == 201
    submission = portal["db_session"].scalar(select(Submission))
    assert submission is not None
    assert client.delete(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
    ).status_code == 204
    assert portal["db_session"].scalar(select(Submission)) is None
    actions = set(
        portal["db_session"].scalars(
            select(AuditLog.action).where(AuditLog.resource == "submission")
        )
    )
    assert {
        "assignment_submission_uploaded",
        "assignment_submission_deleted",
    } <= actions

    assert client.post(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("work.pdf", pdf_bytes(), "application/pdf")},
    ).status_code == 201
    submission = portal["db_session"].scalar(select(Submission))
    submission.status = "graded"
    portal["db_session"].commit()
    graded = client.delete(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
    )
    assert graded.status_code == 409
    assert portal["db_session"].scalar(select(Submission)) is not None

    freeze_clock(portal, datetime(2026, 4, 30, 12, tzinfo=UTC))
    after_deadline = client.delete(
        f"/api/v1/me/assignments/{assignment_id}/submission",
        headers=headers(portal["token_a"]),
    )
    assert after_deadline.status_code == 409


def test_assignment_submission_routes_return_404_for_foreign_ownership(assignments_portal):
    portal = assignments_portal
    student_only_assignment = Assignment(
        tenant_id=portal["tenant_a"].id,
        course_offering_id=portal["offerings"][("A", 3)].id,
        title="Fictional student-only assignment",
        description="Fictional description.",
        total_marks=5,
        starts_at=datetime(2026, 4, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
        availability="Available",
    )
    tenant_b_assignment = Assignment(
        tenant_id=portal["tenant_b"].id,
        course_offering_id=portal["offerings"][("B", 1)].id,
        title="Fictional other tenant assignment",
        description="Fictional description.",
        total_marks=5,
        starts_at=datetime(2026, 4, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
        availability="Available",
    )
    portal["db_session"].add_all((student_only_assignment, tenant_b_assignment))
    portal["db_session"].commit()
    assert portal["client"].get(
        "/api/v1/me", headers=headers(portal["token_a2"])
    ).json()["registration_number"] == "A-FIC-002"
    assert (
        portal["db_session"].scalar(
            select(Enrollment.id).where(
                Enrollment.student_id == portal["student_a2"].id,
                Enrollment.course_offering_id == student_only_assignment.course_offering_id,
            )
        )
        is None
    )
    freeze_clock(portal, datetime(2026, 4, 10, tzinfo=UTC))
    for assignment_id in (tenant_b_assignment.id, uuid4()):
        assert portal["client"].get(
            f"/api/v1/me/assignments/{assignment_id}",
            headers=headers(portal["token_a"]),
        ).status_code == 404
        assert portal["client"].post(
            f"/api/v1/me/assignments/{assignment_id}/submission",
            headers=headers(portal["token_a"]),
            files={"file": ("work.pdf", pdf_bytes(), "application/pdf")},
        ).status_code == 404
        assert portal["client"].delete(
            f"/api/v1/me/assignments/{assignment_id}/submission",
            headers=headers(portal["token_a"]),
        ).status_code == 404
    assert portal["client"].get(
        f"/api/v1/me/assignments/{student_only_assignment.id}",
        headers=headers(portal["token_a2"]),
    ).status_code == 404
    foreign_student = portal["client"].post(
        f"/api/v1/me/assignments/{student_only_assignment.id}/submission",
        headers=headers(portal["token_a2"]),
        files={"file": ("work.pdf", pdf_bytes(), "application/pdf")},
    )
    assert foreign_student.status_code == 404


def test_assignment_repository_tenant_filter_blocks_wrong_tenant_context(assignments_portal):
    portal = assignments_portal
    foreign_assignment = Assignment(
        tenant_id=portal["tenant_b"].id,
        course_offering_id=portal["offerings"][("B", 1)].id,
        title="Fictional tenant-B assignment",
        description="A fictional assignment.",
        total_marks=5,
        starts_at=datetime(2026, 4, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
        availability="Available",
    )
    portal["db_session"].add(foreign_assignment)
    portal["db_session"].commit()
    rows = AssignmentRepository(
        portal["db_session"], portal["tenant_a"].id
    ).list_for_student(portal["student_b"].id)
    assert rows == []


def test_assignments_are_hidden_for_dropped_and_completed_offerings(assignments_portal):
    portal = assignments_portal
    noncurrent_enrollments = (
        portal["enrollments"]["a1-completed"],
        portal["enrollments"]["a1-dropped"],
    )
    hidden = [
        Assignment(
            tenant_id=portal["tenant_a"].id,
            course_offering_id=enrollment.course_offering_id,
            title=f"Fictional {enrollment.status} assignment",
            description="A fictional assignment.",
            total_marks=5,
            starts_at=datetime(2026, 4, 1, tzinfo=UTC),
            deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
            availability="Available",
        )
        for enrollment in noncurrent_enrollments
    ]
    portal["db_session"].add_all(hidden)
    portal["db_session"].commit()
    visible_ids = {
        item["id"]
        for item in portal["client"].get(
            "/api/v1/me/assignments", headers=headers(portal["token_a"])
        ).json()["items"]
    }
    assert visible_ids.isdisjoint(str(assignment.id) for assignment in hidden)


def test_assignment_query_count_does_not_grow_with_assignments(assignments_portal):
    portal = assignments_portal
    statement_count = 0

    def count_selects(_conn, _cursor, statement, _parameters, _context, _executemany):
        nonlocal statement_count
        if statement.lstrip().lower().startswith("select"):
            statement_count += 1

    engine = portal["db_session"].get_bind()
    event.listen(engine, "before_cursor_execute", count_selects)
    try:
        response = portal["client"].get(
            "/api/v1/me/assignments", headers=headers(portal["token_a"])
        )
        initial_count = statement_count
        assert response.status_code == 200
        assert initial_count == 5
        for index in range(10):
            portal["db_session"].add(
                Assignment(
                    tenant_id=portal["tenant_a"].id,
                    course_offering_id=portal["offerings"][("A", 1)].id,
                    title=f"Fictional added assignment {index}",
                    description="Fictional description.",
                    total_marks=2,
                    starts_at=datetime(2026, 4, 1, tzinfo=UTC),
                    deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
                    availability="Available",
                )
            )
        portal["db_session"].commit()
        statement_count = 0
        response = portal["client"].get(
            "/api/v1/me/assignments", headers=headers(portal["token_a"])
        )
        assert response.status_code == 200
        assert statement_count == initial_count
    finally:
        event.remove(engine, "before_cursor_execute", count_selects)


def test_assignment_status_course_filter_and_pagination(assignments_portal):
    portal = assignments_portal
    freeze_clock(portal, datetime(2026, 4, 30, 11, 59, 59, tzinfo=UTC))
    response = portal["client"].get(
        "/api/v1/me/assignments?status=pending&course=FIC001&page=1&page_size=1",
        headers=headers(portal["token_a"]),
    )
    assert response.status_code == 200
    first_page = response.json()
    assert first_page["total"] == 2
    assert first_page["page"] == 1
    assert first_page["page_size"] == 1
    assert first_page["items"][0]["timezone"] == "UTC"
    second_page = portal["client"].get(
        "/api/v1/me/assignments?status=pending&course=FIC001&page=2&page_size=1",
        headers=headers(portal["token_a"]),
    ).json()
    assert second_page["items"][0]["id"] != first_page["items"][0]["id"]

    expired = portal["client"].get(
        "/api/v1/me/assignments?status=expired",
        headers=headers(portal["token_a"]),
    )
    assert expired.status_code == 200
    assert expired.json()["total"] == 0
    assert portal["client"].get(
        "/api/v1/me/assignments?status=overdue",
        headers=headers(portal["token_a"]),
    ).status_code == 422


def test_assignment_brief_download_is_owned_and_forced_as_attachment(assignments_portal):
    portal = assignments_portal
    assignment = portal["assignment"]
    assignment.course_offering_id = portal["offerings"][("A", 3)].id
    assignment.brief_file_name = "fictional brief.pdf"
    assignment.brief_content = pdf_bytes()
    portal["db_session"].commit()

    response = portal["client"].get(
        f"/api/v1/me/assignments/{assignment.id}/brief",
        headers=headers(portal["token_a"]),
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("attachment;")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.content.startswith(b"%PDF-")

    foreign = portal["client"].get(
        f"/api/v1/me/assignments/{assignment.id}/brief",
        headers=headers(portal["token_a2"]),
    )
    assert foreign.status_code == 404


def test_assignment_schema_enforces_constraints_and_tenant_upload_limit(assignments_portal):
    portal = assignments_portal
    tenant = portal["tenant_a"]
    assert tenant.submission_upload_limit_mb == 10
    tenant.submission_upload_limit_mb = 21
    with pytest.raises(IntegrityError):
        portal["db_session"].flush()
    portal["db_session"].rollback()

    invalid_type = Assignment(
        tenant_id=tenant.id,
        course_offering_id=portal["assignment"].course_offering_id,
        title="Fictional invalid assignment type",
        description="A fictional assignment.",
        assignment_type="essay",
        total_marks=2,
        starts_at=datetime(2026, 4, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
        availability="Available",
    )
    portal["db_session"].add(invalid_type)
    with pytest.raises(IntegrityError):
        portal["db_session"].flush()
    portal["db_session"].rollback()

    cross_offering = Assignment(
        tenant_id=tenant.id,
        course_offering_id=portal["offerings"][("B", 1)].id,
        title="Fictional invalid assignment",
        description="Fictional description.",
        total_marks=2,
        starts_at=datetime(2026, 4, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
        availability="Available",
    )
    portal["db_session"].add(cross_offering)
    with pytest.raises(IntegrityError):
        portal["db_session"].flush()
    portal["db_session"].rollback()

    assignment = portal["assignment"]
    enrollment = portal["enrollments"]["a1-enrolled"]
    submission = Submission(
        tenant_id=tenant.id,
        assignment_id=assignment.id,
        enrollment_id=enrollment.id,
        file_name="fictional.pdf",
        file_size=20,
        file_content=pdf_bytes(),
        course_offering_id=portal["assignment"].course_offering_id,
        status="submitted",
    )
    portal["db_session"].add(submission)
    portal["db_session"].commit()
    with pytest.raises(IntegrityError):
        portal["db_session"].add(
            Submission(
                tenant_id=tenant.id,
                assignment_id=assignment.id,
                enrollment_id=enrollment.id,
                file_name="second.pdf",
                file_size=20,
                file_content=pdf_bytes(),
                course_offering_id=portal["assignment"].course_offering_id,
                status="submitted",
            )
        )
        portal["db_session"].flush()
    portal["db_session"].rollback()

    cross_tenant = Submission(
        tenant_id=portal["tenant_b"].id,
        assignment_id=assignment.id,
        enrollment_id=portal["enrollments"]["b1-owned"].id,
        file_name="cross.pdf",
        file_size=20,
        file_content=pdf_bytes(),
        course_offering_id=assignment.course_offering_id,
        status="submitted",
    )
    portal["db_session"].add(cross_tenant)
    with pytest.raises(IntegrityError):
        portal["db_session"].flush()
    portal["db_session"].rollback()


def test_upload_limit_is_applied_to_the_pdf_bytes(assignments_portal):
    portal = assignments_portal
    freeze_clock(portal, datetime(2026, 4, 10, tzinfo=UTC))
    content = pdf_bytes()
    max_bytes = portal["tenant_a"].submission_upload_limit_mb * 1024 * 1024
    oversized = content + b" " * (max_bytes + 1 - len(content))
    response = portal["client"].post(
        f"/api/v1/me/assignments/{portal['assignment'].id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("large.pdf", oversized, "application/pdf")},
    )
    assert response.status_code == 413
    assert portal["db_session"].scalar(select(Submission)) is None


def test_upload_limit_is_configurable_per_tenant(assignments_portal):
    portal = assignments_portal
    portal["tenant_a"].submission_upload_limit_mb = 11
    tenant_b_assignment = Assignment(
        tenant_id=portal["tenant_b"].id,
        course_offering_id=portal["offerings"][("B", 1)].id,
        title="Fictional tenant-B upload assignment",
        description="A fictional assignment.",
        total_marks=5,
        starts_at=datetime(2026, 4, 1, tzinfo=UTC),
        deadline_at=datetime(2026, 4, 30, tzinfo=UTC),
        availability="Available",
    )
    portal["db_session"].add(tenant_b_assignment)
    portal["db_session"].commit()
    freeze_clock(portal, datetime(2026, 4, 10, tzinfo=UTC))
    from io import BytesIO

    from pypdf.generic import DecodedStreamObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    stream = DecodedStreamObject()
    stream.set_data(b"%" + b"x" * (10 * 1024 * 1024 + 1))
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    over_ten_mb = output.getvalue()

    accepted = portal["client"].post(
        f"/api/v1/me/assignments/{portal['assignment'].id}/submission",
        headers=headers(portal["token_a"]),
        files={"file": ("accepted.pdf", over_ten_mb, "application/pdf")},
    )
    rejected = portal["client"].post(
        f"/api/v1/me/assignments/{tenant_b_assignment.id}/submission",
        headers=headers(portal["token_b"]),
        files={"file": ("rejected.pdf", over_ten_mb, "application/pdf")},
    )
    assert accepted.status_code == 201
    assert rejected.status_code == 413


def test_assignment_openapi_exposes_only_confirmed_submission_operations(assignments_portal):
    schema = assignments_portal["client"].get("/openapi.json").json()
    paths = schema["paths"]
    assert "/api/v1/me/assignments" in paths
    assert "/api/v1/me/assignments/{assignment_id}" in paths
    submission_path = "/api/v1/me/assignments/{assignment_id}/submission"
    assert {"post", "delete"} <= set(paths[submission_path])
    assignment_paths = (path for path in paths if path.startswith("/api/v1/me/assignments"))
    assert all("/download" not in path and "/grade" not in path for path in assignment_paths)
