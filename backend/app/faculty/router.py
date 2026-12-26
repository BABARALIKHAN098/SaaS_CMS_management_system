from datetime import timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.schemas import ErrorResponse
from app.core.security import CurrentContext
from app.faculty.repository import FacultyRepository
from app.faculty.roll_repository import RollRepository
from app.faculty.roll_service import now_utc
from app.faculty.schemas import Detail, FacultyDashboard, FacultyProfileResponse, Offering, Roster
from app.timetable.router import tenant_today

router = APIRouter(
    prefix="/faculty",
    tags=["Faculty"],
    responses={code: {"model": ErrorResponse} for code in (401, 403, 404, 422)},
)
Context = Annotated[CurrentContext, Depends(require_role("faculty"))]


def repository(context: Context, db: Session = Depends(get_db)):
    return FacultyRepository(db, context.tenant_id)


Repo = Annotated[FacultyRepository, Depends(repository)]


@router.get("/me", response_model=FacultyProfileResponse)
def faculty_profile(context: Context, repo: Repo):
    return repo.get_by_id(context.faculty_id)


@router.get("/dashboard", response_model=FacultyDashboard)
def faculty_dashboard(context: Context, repo: Repo):
    term = repo.current_term()
    if not term:
        return FacultyDashboard()
    rows = repo.courses(context.faculty_id, term.id)
    by_id = {r.offering_id: r for r in rows}
    classes = []
    today = tenant_today(term.timezone)
    for slot in repo.schedule(list(by_id), today):
        row = by_id[slot.offering_id]
        classes.append(dict(slot, code=row.code, section=row.section, title=row.title))
    offerings, seats = repo.totals(context.faculty_id, term.id)
    rolls = RollRepository(repo.session, context.tenant_id)
    tenant = rolls.tenant()
    now = now_utc()
    hours = tenant.attendance_auto_absent_after_hours + tenant.attendance_edit_window_hours
    first = today - timedelta(days=(hours + 23) // 24)
    awaiting = []
    if rolls.active_profile(context.user_id).status == "active":
        for meeting in rolls.meetings(first, today, faculty_id=context.faculty_id):
            item = meeting.item(tenant, now, True)
            if item.status in ("open", "auto_absent") and item.can_edit:
                awaiting.append(item)
    return FacultyDashboard(
        awaiting=awaiting,
        term_name=term.name,
        offering_count=offerings,
        enrolled_count=seats,
        classes=classes,
    )


@router.get("/courses", response_model=list[Offering])
def assigned_courses(context: Context, repo: Repo, term_id: UUID | None = None):
    return repo.courses(context.faculty_id, term_id)


def owned(offering_id: UUID, context: Context, repo: Repo):
    rows = repo.courses(context.faculty_id, offering_id=offering_id)
    if not rows:
        raise HTTPException(404, "not_found")
    return rows[0]


@router.get("/courses/{offering_id}", response_model=Detail)
def faculty_course(repo: Repo, row=Depends(owned)):
    return dict(row, timetable=repo.schedule([row.offering_id]))


@router.get("/courses/{offering_id}/students", response_model=Roster)
def enrolled_students(
    repo: Repo,
    row=Depends(owned),
    page: int = Query(1, ge=1, le=1000000),
    page_size: int = Query(20, ge=1, le=100),
):
    return Roster(
        items=repo.roster(row.offering_id, page, page_size),
        page=page,
        page_size=page_size,
        total=row.enrolled_count,
    )
