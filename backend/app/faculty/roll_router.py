from datetime import date
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.schemas import ErrorResponse
from app.faculty import roll_service as service
from app.faculty.roll_repository import RollRepository
from app.faculty.roll_schemas import Classes, CourseAttendance, RollCall, Submission
from app.faculty.router import Context

router = APIRouter(
    prefix="/faculty",
    tags=["Faculty attendance"],
    responses={n: {"model": ErrorResponse} for n in (401, 403, 404, 409, 422)},
)


def attendance_repository(context: Context, db: Session = Depends(get_db)):
    return RollRepository(db, context.tenant_id)


Repo = Annotated[RollRepository, Depends(attendance_repository)]


@router.get(
    "/attendance/classes", response_model=Classes, summary="List assigned classes by tenant date"
)
def classes(context: Context, repo: Repo, day: date | None = Query(None, alias="date")):
    tenant = repo.tenant()
    now = service.now_utc()
    day = day or now.astimezone(ZoneInfo(tenant.timezone)).date()
    active = repo.active_profile(context.user_id).status == "active"
    items = [
        m.item(tenant, now, active) for m in repo.meetings(day, day, faculty_id=context.faculty_id)
    ]
    return Classes(day=day, timezone=tenant.timezone, items=items)


@router.get(
    "/attendance/sessions/{session_key}",
    response_model=RollCall,
    summary="Read the eligible roster and server deadline",
)
def read_roll(session_key: str, context: Context, repo: Repo):
    meeting = service.get_meeting(repo, context.faculty_id, session_key)
    tenant = repo.tenant()
    active = repo.active_profile(context.user_id).status == "active"
    rows = repo.roster_at(meeting, meeting.start(tenant))
    return service.roster_view(meeting, tenant, service.now_utc(), active, rows)


@router.put(
    "/attendance/sessions/{session_key}",
    response_model=RollCall,
    summary="Submit a complete roster or correct its current version",
)
def submit(session_key: str, body: Submission, request: Request, context: Context, repo: Repo):
    meeting = service.get_meeting(repo, context.faculty_id, session_key, write=True)
    tenant = repo.tenant()
    if repo.active_profile(context.user_id).status != "active":
        raise HTTPException(403, "Forbidden")
    rows = repo.roster_at(meeting, meeting.start(tenant))
    now = service.now_utc()
    item = meeting.item(tenant, now, True)
    if item.status in ("not_started", "holiday", "cancelled"):
        raise HTTPException(422, "unavailable_class")
    if not item.can_edit:
        raise HTTPException(409, "attendance_locked")
    marks = service.validate_roster(rows, body)
    if body.version != (meeting.roll.version if meeting.roll else 0):
        raise HTTPException(409, "attendance_changed")
    service.save(
        repo,
        meeting,
        tenant,
        now,
        rows,
        context=context,
        marks=marks,
        ip=request.client.host if request.client else None,
    )
    result = service.roster_view(meeting, tenant, now, True, rows, marks)
    repo.session.commit()
    return result


@router.get(
    "/courses/{offering_id}/attendance/summary",
    response_model=CourseAttendance,
    summary="Review individual attendance and course-wide risk",
)
def attendance_summary(
    offering_id: UUID,
    context: Context,
    repo: Repo,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort: Literal["percentage"] = "percentage",
    order: Literal["asc", "desc"] = "asc",
    at_risk_only: bool = False,
):
    if not repo.owned(context.faculty_id, offering_id):
        raise HTTPException(404, "not_found")
    return service.summary(
        repo,
        offering_id,
        repo.tenant().attendance_minimum_percent,
        page,
        page_size,
        at_risk_only,
        order,
    )
