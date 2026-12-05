from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.academics.repository import (
    EnrollmentRepository,
    StudentRepository,
    TenantRepository,
    TermRepository,
)
from app.academics.schemas import (
    AtRiskCourse,
    Dashboard,
    EnrollmentDetail,
    EnrollmentListItem,
    EnrollmentPage,
    PublicTheme,
)
from app.attendance.calculations import calculate_attendance
from app.attendance.repository import AttendanceRepository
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
    "/me/enrollments",
    response_model=EnrollmentPage,
    summary="List the signed-in student's enrollments",
    responses=ERROR_RESPONSES,
)
def list_enrollments(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
    status_filter: Literal["enrolled", "completed", "dropped"] = Query(
        default="enrolled", alias="status"
    ),
    term_id: UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> EnrollmentPage:
    term_repository = TermRepository(db, context.tenant_id)
    selected_term_id = term_id
    if selected_term_id is None:
        current_term = term_repository.get_current()
        if current_term is None:
            return EnrollmentPage(items=[], page=page, page_size=page_size, total=0)
        selected_term_id = current_term.id

    repository = EnrollmentRepository(db, context.tenant_id)
    total = repository.count_for_student(
        context.student_id, status=status_filter, term_id=selected_term_id
    )
    rows = repository.list_for_student(
        context.student_id,
        status=status_filter,
        term_id=selected_term_id,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return EnrollmentPage(
        items=[
            EnrollmentListItem(
                id=enrollment.id,
                status=enrollment.status,
                course_code=course.code,
                course_title=course.title,
                credit_hours=course.credit_hours,
                section=offering.section,
                instructor_name=offering.instructor_name,
                room=offering.room,
                term_name=term.name,
            )
            for enrollment, course, offering, term in rows
        ],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/me/enrollments/{enrollment_id}",
    response_model=EnrollmentDetail,
    summary="Get one of the signed-in student's enrollments",
    responses=ERROR_RESPONSES,
)
def get_enrollment(
    enrollment_id: UUID,
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
) -> EnrollmentDetail:
    row = EnrollmentRepository(db, context.tenant_id).get_student_detail(
        context.student_id, enrollment_id
    )
    if row is None:
        raise HTTPException(status_code=404, detail="not_found")
    enrollment, course, offering, term = row
    return EnrollmentDetail(
        id=enrollment.id,
        status=enrollment.status,
        course_code=course.code,
        course_title=course.title,
        credit_hours=course.credit_hours,
        section=offering.section,
        instructor_name=offering.instructor_name,
        room=offering.room,
        term_name=term.name,
        enrolled_at=enrollment.enrolled_at,
        description=course.description,
        schedule_note=offering.schedule_note,
    )


@router.get(
    "/me/theme",
    response_model=PublicTheme,
    summary="Get the signed-in student's university theme",
    responses=ERROR_RESPONSES,
)
def get_theme(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
) -> PublicTheme:
    tenant = TenantRepository(db, context.tenant_id).get_public_theme()
    if tenant is None:
        raise HTTPException(status_code=404, detail="not_found")
    return PublicTheme(
        name=tenant.name,
        logo_url=tenant.logo_url,
        primary_color=tenant.primary_color,
        login_background_url=tenant.login_background_url,
    )


@router.get(
    "/me/dashboard",
    response_model=Dashboard,
    summary="Get dashboard data for the signed-in student",
    responses=ERROR_RESPONSES,
)
def get_dashboard(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
) -> Dashboard:
    profile = StudentRepository(db, context.tenant_id).get_dashboard_profile(
        context.student_id
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="not_found")
    student, _program_name, current_term_id, current_term_name, minimum_percent = profile
    if current_term_id is None:
        return Dashboard(
            full_name=student.full_name,
            registration_number=student.registration_number,
            current_term_name=None,
            enrolled_courses=0,
            overall_attendance_percent=None,
            at_risk_courses=[],
        )

    rows = AttendanceRepository(db, context.tenant_id).dashboard_course_totals(
        context.student_id, current_term_id
    )
    present = sum(row.present for row in rows)
    late = sum(row.late for row in rows)
    absent = sum(row.absent for row in rows)
    leave = sum(row.leave for row in rows)
    overall = calculate_attendance(
        present=present,
        late=late,
        absent=absent,
        leave=leave,
        minimum_percent=minimum_percent,
    )
    at_risk_courses = []
    for row in rows:
        summary = calculate_attendance(
            present=row.present,
            late=row.late,
            absent=row.absent,
            leave=row.leave,
            minimum_percent=minimum_percent,
        )
        if summary.at_risk and summary.percent is not None:
            at_risk_courses.append(
                AtRiskCourse(
                    enrollment_id=row.enrollment_id,
                    course_code=row.course_code,
                    title=row.course_title,
                    percent=summary.percent,
                )
            )
    return Dashboard(
        full_name=student.full_name,
        registration_number=student.registration_number,
        current_term_name=current_term_name,
        enrolled_courses=sum(row.enrollment_count for row in rows),
        overall_attendance_percent=overall.percent,
        at_risk_courses=at_risk_courses,
    )
