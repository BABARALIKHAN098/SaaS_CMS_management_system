from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.academics.repository import EnrollmentRepository, TenantRepository, TermRepository
from app.attendance.calculations import calculate_attendance
from app.attendance.repository import AttendanceRepository
from app.attendance.schemas import (
    AttendanceRecordItem,
    AttendanceRecordPage,
    AttendanceSummaryItem,
    AttendanceSummaryPage,
)
from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.schemas import ErrorResponse
from app.core.security import CurrentContext

router = APIRouter()

STUDENT_CONTEXT = Annotated[CurrentContext, Depends(require_role("student"))]
ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Authentication required"},
    403: {"model": ErrorResponse, "description": "Student role required"},
    404: {"model": ErrorResponse, "description": "Resource not found"},
    422: {"model": ErrorResponse, "description": "Invalid request"},
}


@router.get(
    "/me/attendance",
    response_model=AttendanceSummaryPage,
    summary="Get attendance summaries for the current term",
    responses=ERROR_RESPONSES,
)
def get_attendance_summary(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
    course_offering_id: UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AttendanceSummaryPage:
    minimum_percent = TenantRepository(
        db, context.tenant_id
    ).get_attendance_minimum_percent()
    current_term = TermRepository(db, context.tenant_id).get_current()
    if current_term is None:
        return AttendanceSummaryPage(
            items=[],
            page=page,
            page_size=page_size,
            total=0,
            minimum_percent=minimum_percent,
        )

    repository = AttendanceRepository(db, context.tenant_id)
    total = repository.count_student_summaries(
        context.student_id, current_term.id, course_offering_id
    )
    rows = repository.summary_for_student(
        context.student_id,
        current_term.id,
        course_offering_id,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    items = []
    for row in rows:
        summary = calculate_attendance(
            present=row.present,
            late=row.late,
            absent=row.absent,
            leave=row.leave,
            minimum_percent=minimum_percent,
        )
        items.append(
            AttendanceSummaryItem(
                enrollment_id=row.enrollment_id,
                course_offering_id=row.course_offering_id,
                course_code=row.course_code,
                course_title=row.course_title,
                total_classes=summary.total_classes,
                present=row.present,
                late=row.late,
                absent=row.absent,
                leave=row.leave,
                percent=summary.percent,
                at_risk=summary.at_risk,
            )
        )
    return AttendanceSummaryPage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        minimum_percent=minimum_percent,
    )


@router.get(
    "/me/attendance/{enrollment_id}",
    response_model=AttendanceRecordPage,
    summary="Get attendance records for one of the student's enrollments",
    responses=ERROR_RESPONSES,
)
def get_attendance_records(
    enrollment_id: UUID,
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
    from_date: date | None = None,
    to_date: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AttendanceRecordPage:
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(status_code=422, detail="invalid_request")

    enrollments = EnrollmentRepository(db, context.tenant_id)
    if enrollments.get_owned(context.student_id, enrollment_id) is None:
        raise HTTPException(status_code=404, detail="not_found")

    repository = AttendanceRepository(db, context.tenant_id)
    total = repository.count_records_for_enrollment(
        enrollment_id,
        from_date=from_date,
        to_date=to_date,
    )
    records = repository.records_for_enrollment(
        enrollment_id,
        from_date=from_date,
        to_date=to_date,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return AttendanceRecordPage(
        items=[
            AttendanceRecordItem(
                class_date=record.class_date,
                status=record.status,
                remarks=record.remarks,
            )
            for record in records
        ],
        page=page,
        page_size=page_size,
        total=total,
    )
