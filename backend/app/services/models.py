from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class TenantModule(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "tenant_modules"
    __table_args__ = (UniqueConstraint("tenant_id", "module"),)

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    module: Mapped[str] = mapped_column(String(60))


class HelpTicket(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "help_tickets"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "student_id"], ["students.tenant_id", "students.id"]),
        CheckConstraint("status IN ('open', 'in_progress', 'resolved', 'closed')"),
        Index("ix_help_tickets_student_created", "tenant_id", "student_id", "created_at"),
    )

    tenant_id: Mapped[UUID]
    student_id: Mapped[UUID]
    category: Mapped[str] = mapped_column(String(80))
    subject: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default="open")


class HelpMessage(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "help_ticket_messages"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "ticket_id"], ["help_tickets.tenant_id", "help_tickets.id"]
        ),
        CheckConstraint("author_type IN ('student', 'staff')"),
        Index("ix_help_messages_ticket_created", "tenant_id", "ticket_id", "created_at"),
    )

    tenant_id: Mapped[UUID]
    ticket_id: Mapped[UUID]
    author_type: Mapped[str] = mapped_column(String(12))
    body: Mapped[str] = mapped_column(Text)


class LibraryItem(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "library_items"
    __table_args__ = (Index("ix_library_tenant_title", "tenant_id", "title"),)

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(160))
    category: Mapped[str | None] = mapped_column(String(80))
    isbn: Mapped[str | None] = mapped_column(String(20))
    availability: Mapped[str] = mapped_column(String(40), server_default="Available")
    shelf_location: Mapped[str | None] = mapped_column(String(120))


class OfficeContact(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "office_contacts"
    __table_args__ = (Index("ix_office_contacts_tenant_name", "tenant_id", "office_name"),)

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    office_name: Mapped[str] = mapped_column(String(160))
    role: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(40))
    email: Mapped[str | None] = mapped_column(String(254))
    hours: Mapped[str | None] = mapped_column(String(160))
