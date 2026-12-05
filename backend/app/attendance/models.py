from datetime import date
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class AttendanceRecord(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "enrollment_id", "class_date", name="uq_attendance_enrollment_date"
        ),
        UniqueConstraint("tenant_id", "id", name="uq_attendance_records_tenant_id_id"),
        CheckConstraint(
            "status IN ('present', 'absent', 'late', 'leave')", name="ck_attendance_status"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "enrollment_id"],
            ["enrollments.tenant_id", "enrollments.id"],
            name="fk_attendance_tenant_enrollment",
        ),
        Index("ix_attendance_tenant_enrollment", "tenant_id", "enrollment_id"),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    enrollment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    remarks: Mapped[str | None] = mapped_column(Text)
