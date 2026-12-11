from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.academics.models import Student
from app.core.repository import BaseRepository
from app.services.models import HelpMessage, HelpTicket, LibraryItem, OfficeContact, TenantModule


class ServicesRepository(BaseRepository[HelpTicket]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, HelpTicket)

    def modules(self):
        return list(
            self.session.scalars(
                select(TenantModule.module)
                .where(TenantModule.tenant_id == self.tenant_id)
                .order_by(TenantModule.module)
            )
        )

    def _tickets(self, student_id: UUID):
        return select(HelpTicket).where(
            HelpTicket.tenant_id == self.tenant_id,
            HelpTicket.student_id == student_id,
        )

    def tickets(self, student_id: UUID, offset: int, limit: int):
        return list(
            self.session.scalars(
                self._tickets(student_id)
                .order_by(HelpTicket.created_at.desc(), HelpTicket.id)
                .offset(offset)
                .limit(limit)
            )
        )

    def ticket(self, student_id: UUID, ticket_id: UUID, *, lock: bool = False):
        statement = self._tickets(student_id).where(HelpTicket.id == ticket_id)
        return self.session.scalar(statement.with_for_update() if lock else statement)

    def recent_ticket_count(self, student_id: UUID, since: datetime):
        self.session.execute(
            select(Student.id)
            .where(Student.tenant_id == self.tenant_id, Student.id == student_id)
            .with_for_update()
        )
        return self.session.scalar(
            select(func.count()).select_from(
                self._tickets(student_id).where(HelpTicket.created_at >= since).subquery()
            )
        )

    def messages(self, ticket_id: UUID):
        return list(
            self.session.scalars(
                select(HelpMessage)
                .where(HelpMessage.tenant_id == self.tenant_id, HelpMessage.ticket_id == ticket_id)
                .order_by(HelpMessage.created_at, HelpMessage.id)
            )
        )

    def search(self, query: str, offset: int, limit: int):
        query = query.lower()
        return list(
            self.session.scalars(
                select(LibraryItem)
                .where(
                    LibraryItem.tenant_id == self.tenant_id,
                    or_(
                        func.lower(LibraryItem.title).startswith(query, autoescape=True),
                        func.lower(LibraryItem.author).startswith(query, autoescape=True),
                        func.lower(LibraryItem.isbn).startswith(query, autoescape=True),
                    ),
                )
                .order_by(LibraryItem.title, LibraryItem.id)
                .offset(offset)
                .limit(limit)
            )
        )

    def contacts(self):
        return list(
            self.session.scalars(
                select(OfficeContact)
                .where(OfficeContact.tenant_id == self.tenant_id)
                .order_by(OfficeContact.office_name, OfficeContact.id)
            )
        )
