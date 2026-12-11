from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.security import CurrentContext
from app.services.models import HelpMessage, HelpTicket
from app.services.repository import ServicesRepository

router = APIRouter()
StudentContext = Annotated[CurrentContext, Depends(require_role("student"))]
Database = Annotated[Session, Depends(get_db)]
Page = Annotated[int, Query(ge=1, le=100000)]
PageSize = Annotated[int, Query(ge=1, le=100)]
BodyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)]


class EnabledModules(BaseModel):
    enabled: list[str]


class TicketInput(BaseModel):
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    subject: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    description: BodyText


class ReplyInput(BaseModel):
    body: BodyText


class TicketItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: str
    subject: str
    description: str
    status: str
    created_at: datetime


class TicketList(BaseModel):
    items: list[TicketItem]


class ReplyItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    author_type: str
    body: str
    created_at: datetime


class TicketDetail(TicketItem):
    messages: list[ReplyItem]


class BookItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    author: str
    category: str | None
    isbn: str | None
    availability: str
    shelf_location: str | None


class BookList(BaseModel):
    items: list[BookItem]


class OfficeItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    office_name: str
    role: str
    phone: str | None
    email: str | None
    hours: str | None


class OfficeList(BaseModel):
    items: list[OfficeItem]


@router.get("/me/modules")
def get_modules(context: StudentContext, db: Database) -> EnabledModules:
    return EnabledModules(enabled=ServicesRepository(db, context.tenant_id).modules())


@router.get("/me/help-desk/tickets")
def get_tickets(
    context: StudentContext, db: Database, page: Page = 1, page_size: PageSize = 20
) -> TicketList:
    items = ServicesRepository(db, context.tenant_id).tickets(
        context.student_id, (page - 1) * page_size, page_size
    )
    return TicketList(items=[TicketItem.model_validate(item) for item in items])


@router.post("/me/help-desk/tickets", status_code=201)
def create_ticket(payload: TicketInput, context: StudentContext, db: Database) -> TicketItem:
    repository = ServicesRepository(db, context.tenant_id)
    now = datetime.now(UTC)
    recent = repository.recent_ticket_count(context.student_id, now - timedelta(hours=1))
    if recent >= 5:
        raise HTTPException(status_code=429, detail="rate_limited")
    ticket = repository.add(HelpTicket(student_id=context.student_id, **payload.model_dump()))
    db.flush()
    result = TicketItem.model_validate(ticket)
    db.commit()
    return result


@router.get("/me/help-desk/tickets/{ticket_id}")
def get_ticket(ticket_id: UUID, context: StudentContext, db: Database) -> TicketDetail:
    repository = ServicesRepository(db, context.tenant_id)
    ticket = repository.ticket(context.student_id, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="not_found")
    return TicketDetail(
        **TicketItem.model_validate(ticket).model_dump(),
        messages=[ReplyItem.model_validate(message) for message in repository.messages(ticket.id)],
    )


@router.post("/me/help-desk/tickets/{ticket_id}/messages", status_code=201)
def reply_to_ticket(
    ticket_id: UUID, payload: ReplyInput, context: StudentContext, db: Database
) -> ReplyItem:
    repository = ServicesRepository(db, context.tenant_id)
    ticket = repository.ticket(context.student_id, ticket_id, lock=True)
    if ticket is None:
        raise HTTPException(status_code=404, detail="not_found")
    if ticket.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="ticket_closed")
    message = HelpMessage(
        tenant_id=context.tenant_id, ticket_id=ticket.id, author_type="student", body=payload.body
    )
    db.add(message)
    db.flush()
    result = ReplyItem.model_validate(message)
    db.commit()
    return result


@router.get("/me/library/search")
def search_library(
    context: StudentContext,
    db: Database,
    q: Annotated[str, Query(max_length=100)] = "",
    page: Page = 1,
    page_size: PageSize = 20,
) -> BookList:
    repository = ServicesRepository(db, context.tenant_id)
    if "library" not in repository.modules():
        raise HTTPException(status_code=404, detail="not_found")
    items = repository.search(q.strip(), (page - 1) * page_size, page_size)
    return BookList(items=[BookItem.model_validate(item) for item in items])


@router.get("/me/contacts")
def get_contacts(context: StudentContext, db: Database) -> OfficeList:
    offices = ServicesRepository(db, context.tenant_id).contacts()
    return OfficeList(items=[OfficeItem.model_validate(office) for office in offices])
