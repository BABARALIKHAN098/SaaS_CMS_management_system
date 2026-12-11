from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AfterValidator, BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.security import CurrentContext
from app.events.repository import EventRepository, NoticeRepository, NotificationRepository

router = APIRouter()
StudentContext = Annotated[CurrentContext, Depends(require_role("student"))]
Database = Annotated[Session, Depends(get_db)]
Page = Annotated[int, Query(ge=1, le=100000)]
PageSize = Annotated[int, Query(ge=1, le=100)]


def normalize_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


UtcDateTime = Annotated[datetime, AfterValidator(normalize_utc)]


class EventItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    venue: str | None
    organiser: str | None
    starts_at: UtcDateTime
    ends_at: UtcDateTime


class AnnouncementItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    body: str
    pinned: bool
    published_at: UtcDateTime


class NotificationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: str
    title: str
    message: str
    link: str | None
    created_at: UtcDateTime
    read_at: UtcDateTime | None


class EventList(BaseModel):
    items: list[EventItem]


class AnnouncementList(BaseModel):
    items: list[AnnouncementItem]


class NotificationList(BaseModel):
    items: list[NotificationItem]
    unread_count: int


@router.get("/me/events")
def list_events(
    context: StudentContext,
    db: Database,
    period: Literal["upcoming", "past"] = "upcoming",
    page: Page = 1,
    page_size: PageSize = 20,
) -> EventList:
    repository = EventRepository(db, context.tenant_id)
    items = repository.published_events(
        datetime.now(UTC), period == "past", (page - 1) * page_size, page_size
    )
    return EventList(items=[EventItem.model_validate(item) for item in items])


@router.get("/me/events/{event_id}")
def get_event(event_id: UUID, context: StudentContext, db: Database) -> EventItem:
    item = EventRepository(db, context.tenant_id).published_event(event_id)
    if item is None:
        raise HTTPException(status_code=404, detail="not_found")
    return EventItem.model_validate(item)


@router.get("/me/announcements")
def list_announcements(
    context: StudentContext, db: Database, page: Page = 1, page_size: PageSize = 20
) -> AnnouncementList:
    items = NoticeRepository(db, context.tenant_id).announcements(
        context.student_id, datetime.now(UTC), (page - 1) * page_size, page_size
    )
    return AnnouncementList(items=[AnnouncementItem.model_validate(item) for item in items])


@router.get("/me/notifications")
def list_notifications(
    context: StudentContext, db: Database, page: Page = 1, page_size: PageSize = 20
) -> NotificationList:
    items, unread = NotificationRepository(db, context.tenant_id).inbox(
        context.student_id, (page - 1) * page_size, page_size
    )
    return NotificationList(
        items=[NotificationItem.model_validate(item) for item in items], unread_count=unread
    )


@router.post("/me/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: UUID, context: StudentContext, db: Database
) -> NotificationItem:
    item = NotificationRepository(db, context.tenant_id).mark_read(
        context.student_id, notification_id, datetime.now(UTC)
    )
    if item is None:
        raise HTTPException(status_code=404, detail="not_found")
    response = NotificationItem.model_validate(item)
    db.commit()
    return response
