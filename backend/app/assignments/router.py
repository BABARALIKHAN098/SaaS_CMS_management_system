from datetime import UTC, datetime
from math import ceil
from pathlib import PurePath
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.assignments.clock import Clock, get_clock
from app.assignments.models import Submission
from app.assignments.pdf import InvalidPDF, validate_pdf
from app.assignments.repository import AssignmentRepository
from app.assignments.schemas import AssignmentItem, AssignmentList, SubmissionReceipt
from app.auth.models import AuditLog
from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.schemas import ErrorResponse
from app.core.security import CurrentContext

router = APIRouter()
STUDENT_CONTEXT = Annotated[CurrentContext, Depends(require_role("student"))]
DB_SESSION = Annotated[Session, Depends(get_db)]
BACKEND_CLOCK = Annotated[Clock, Depends(get_clock)]
ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Authentication required"},
    403: {"model": ErrorResponse, "description": "Student role required"},
    404: {"model": ErrorResponse, "description": "Resource not found"},
    422: {"model": ErrorResponse, "description": "Invalid request"},
}


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _status(now: datetime, deadline: datetime, submission: Submission | None) -> str:
    if submission is not None:
        return submission.status
    return "expired" if now >= _utc(deadline) else "pending"


def _item(row, now: datetime) -> AssignmentItem:
    assignment, course, _offering, _enrollment, submission, timezone = row
    deadline = _utc(assignment.deadline_at)
    starts_at = _utc(assignment.starts_at)
    submission_open = starts_at <= now < deadline and submission is None
    return AssignmentItem(
        id=assignment.id,
        course_code=course.code,
        course_title=course.title,
        title=assignment.title,
        description=assignment.description,
        assignment_type=assignment.assignment_type,
        total_marks=assignment.total_marks,
        starts_at=starts_at,
        deadline_at=deadline,
        timezone=timezone,
        days_left=(
            None
            if now >= deadline
            else max(1, ceil((deadline - now).total_seconds() / 86400))
        ),
        availability=assignment.availability,
        brief_available=assignment.brief_content is not None,
        status=_status(now, assignment.deadline_at, submission),
        submission_file_name=submission.file_name if submission is not None else None,
        submission_open=submission_open,
        can_delete_submission=(
            submission is not None and submission.status == "submitted" and now < deadline
        ),
    )


def _submission_context(repository, student_id: UUID, assignment_id: UUID):
    row = repository.submission_context(student_id, assignment_id)
    if row is None:
        raise HTTPException(status_code=404, detail="not_found")
    return row


@router.get(
    "/me/assignments",
    response_model=AssignmentList,
    summary="List assignments for the signed-in student's enrolled courses",
    description=(
        "Assignment status is pending, submitted, graded, or expired; there is no overdue state."
    ),
    responses=ERROR_RESPONSES,
)
def list_assignments(
    context: STUDENT_CONTEXT,
    db: DB_SESSION,
    clock: BACKEND_CLOCK,
    status_filter: Literal["pending", "submitted", "graded", "expired"] | None = Query(
        default=None, alias="status", pattern="^(pending|submitted|graded|expired)$"
    ),
    course: str | None = Query(default=None, min_length=1, max_length=32),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AssignmentList:
    now = _utc(clock())
    repository = AssignmentRepository(db, context.tenant_id)
    total = repository.count_for_student(
        context.student_id, status=status_filter, course=course, now=now
    )
    rows = repository.list_for_student(
        context.student_id,
        status=status_filter,
        course=course,
        now=now,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return AssignmentList(
        items=[_item(row, now) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/me/assignments/{assignment_id}",
    response_model=AssignmentItem,
    summary="Get an assignment available to the signed-in student",
    responses={
        **ERROR_RESPONSES,
        404: {"model": ErrorResponse, "description": "Assignment not found"},
    },
)
def get_assignment(
    assignment_id: UUID,
    context: STUDENT_CONTEXT,
    db: DB_SESSION,
    clock: BACKEND_CLOCK,
) -> AssignmentItem:
    now = _utc(clock())
    rows = AssignmentRepository(db, context.tenant_id).list_for_student(
        context.student_id, assignment_id=assignment_id, now=now
    )
    if not rows:
        raise HTTPException(status_code=404, detail="not_found")
    return _item(rows[0], now)


@router.get(
    "/me/assignments/{assignment_id}/brief",
    summary="Download an assignment brief available to the signed-in student",
    response_class=Response,
    responses={**ERROR_RESPONSES, 200: {"description": "PDF assignment brief"}},
)
def download_brief(
    assignment_id: UUID,
    context: STUDENT_CONTEXT,
    db: DB_SESSION,
) -> Response:
    assignment = AssignmentRepository(db, context.tenant_id).get_for_student(
        context.student_id, assignment_id
    )
    if assignment is None or assignment.brief_content is None:
        raise HTTPException(status_code=404, detail="not_found")
    filename = PurePath(
        (assignment.brief_file_name or "assignment-brief.pdf").replace("\\", "/")
    ).name
    disposition = f"attachment; filename*=UTF-8''{quote(filename, safe='')}"
    return Response(
        content=assignment.brief_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": disposition,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/me/assignments/{assignment_id}/submission",
    response_model=SubmissionReceipt,
    status_code=201,
    summary="Submit a PDF for an assignment",
    responses={
        404: {"description": "Assignment not found"},
        409: {"description": "Submission is closed, not open, or already exists"},
        413: {"description": "PDF exceeds the tenant upload limit"},
        422: {"description": "Invalid PDF"},
    },
)
async def upload_submission(
    assignment_id: UUID,
    context: STUDENT_CONTEXT,
    db: DB_SESSION,
    clock: BACKEND_CLOCK,
    file: Annotated[UploadFile, File()],
) -> SubmissionReceipt:
    repository = AssignmentRepository(db, context.tenant_id)
    assignment, enrollment, existing, limit_mb = _submission_context(
        repository, context.student_id, assignment_id
    )
    now = _utc(clock())
    if now < _utc(assignment.starts_at):
        raise HTTPException(status_code=409, detail="submission_not_open")
    if now >= _utc(assignment.deadline_at):
        raise HTTPException(status_code=409, detail="submission_closed")
    if existing is not None:
        raise HTTPException(status_code=409, detail="submission_exists")

    max_bytes = limit_mb * 1024 * 1024
    content = await file.read(max_bytes + 1)
    if not content:
        raise HTTPException(status_code=422, detail="invalid_pdf")
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="submission_too_large")
    try:
        validate_pdf(content)
    except InvalidPDF as exc:
        raise HTTPException(status_code=422, detail="invalid_pdf") from exc

    original_name = file.filename or "submission.pdf"
    safe_name = PurePath(original_name.replace("\\", "/")).name[:255] or "submission.pdf"
    submission = Submission(
        tenant_id=context.tenant_id,
        assignment_id=assignment.id,
        enrollment_id=enrollment.id,
        course_offering_id=assignment.course_offering_id,
        file_name=safe_name,
        file_size=len(content),
        file_content=content,
        status="submitted",
    )
    db.add(submission)
    try:
        db.flush()
        db.add(
            AuditLog(
                tenant_id=context.tenant_id,
                user_id=context.user_id,
                action="assignment_submission_uploaded",
                resource="submission",
                resource_id=str(submission.id),
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="submission_exists") from exc
    db.refresh(submission)
    return SubmissionReceipt(
        status=submission.status,
        file_name=submission.file_name,
        file_size=submission.file_size,
        submitted_at=submission.created_at,
    )


@router.delete(
    "/me/assignments/{assignment_id}/submission",
    status_code=204,
    summary="Delete the signed-in student's ungraded submission",
    responses={
        404: {"description": "Assignment or submission not found"},
        409: {"description": "The deadline has passed or the submission is graded"},
    },
)
def delete_submission(
    assignment_id: UUID,
    context: STUDENT_CONTEXT,
    db: DB_SESSION,
    clock: BACKEND_CLOCK,
) -> None:
    repository = AssignmentRepository(db, context.tenant_id)
    assignment, _enrollment, submission, _limit_mb = _submission_context(
        repository, context.student_id, assignment_id
    )
    if submission is None:
        raise HTTPException(status_code=404, detail="not_found")
    if _utc(clock()) >= _utc(assignment.deadline_at):
        raise HTTPException(status_code=409, detail="submission_closed")
    if submission.status == "graded":
        raise HTTPException(status_code=409, detail="submission_graded")

    submission_id = submission.id
    db.add(
        AuditLog(
            tenant_id=context.tenant_id,
            user_id=context.user_id,
            action="assignment_submission_deleted",
            resource="submission",
            resource_id=str(submission_id),
        )
    )
    db.delete(submission)
    db.commit()
