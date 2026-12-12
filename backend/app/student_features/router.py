from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.security import CurrentContext
from app.student_features.repository import CalendarRepository, PreferenceRepository

router = APIRouter()
StudentContext = Annotated[CurrentContext, Depends(require_role("student"))]
Database = Annotated[Session, Depends(get_db)]
ColorMode = Literal["light", "dark"]


class CalendarItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    category: Literal["term", "holiday", "registration", "deadline"]
    description: str | None
    starts_on: date
    ends_on: date


class CalendarPage(BaseModel):
    items: list[CalendarItem]
    has_more: bool


class Preferences(BaseModel):
    color_mode: ColorMode | None


class PreferenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    color_mode: ColorMode


@router.get("/me/calendar")
def get_calendar(
    context: StudentContext,
    db: Database,
    start: date | None = None,
    end: date | None = None,
    page: int = Query(1, ge=1, le=100000),
    page_size: int = Query(20, ge=1, le=100),
) -> CalendarPage:
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=422, detail="invalid_request")
    items = CalendarRepository(db, context.tenant_id).events(
        start, end, (page - 1) * page_size, page_size + 1
    )
    return CalendarPage(
        items=[CalendarItem.model_validate(item) for item in items[:page_size]],
        has_more=len(items) > page_size,
    )


@router.get("/me/preferences")
def get_preferences(context: StudentContext, db: Database) -> Preferences:
    mode = PreferenceRepository(db, context.tenant_id).get_color_mode(context.student_id)
    return Preferences(color_mode=mode)


@router.put("/me/preferences")
def put_preferences(payload: PreferenceInput, context: StudentContext, db: Database) -> Preferences:
    mode = PreferenceRepository(db, context.tenant_id).update_color_mode(
        context.student_id, payload.color_mode
    )
    if mode is None:
        raise HTTPException(status_code=404, detail="not_found")
    db.commit()
    return Preferences(color_mode=mode)
