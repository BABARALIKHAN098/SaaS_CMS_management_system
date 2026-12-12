from datetime import date
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class AcademicCalendarEvent(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "academic_calendar_events"
    __table_args__ = (
        CheckConstraint("ends_on >= starts_on", name="ck_academic_calendar_range"),
        CheckConstraint(
            "category IN ('term', 'holiday', 'registration', 'deadline')",
            name="ck_academic_calendar_category",
        ),
        Index("ix_academic_calendar_tenant_start", "tenant_id", "starts_on"),
    )

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    title: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(Text)
    starts_on: Mapped[date]
    ends_on: Mapped[date]
