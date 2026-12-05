from datetime import date, time
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class ClassSession(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "class_sessions"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "course_offering_id",
            "weekday",
            "start_time",
            name="uq_class_sessions_tenant_offering_weekday_start",
        ),
        UniqueConstraint("tenant_id", "id", name="uq_class_sessions_tenant_id_id"),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_class_sessions_weekday"),
        CheckConstraint("end_time > start_time", name="ck_class_sessions_time_range"),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
            name="fk_class_sessions_tenant_offering",
        ),
        Index(
            "ix_class_sessions_tenant_offering_weekday",
            "tenant_id",
            "course_offering_id",
            "weekday",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    course_offering_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room: Mapped[str | None] = mapped_column(String(80))


class MakeupClass(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "makeup_classes"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_makeup_classes_tenant_id_id"),
        CheckConstraint("end_time > start_time", name="ck_makeup_classes_time_range"),
        CheckConstraint(
            "status IN ('scheduled', 'held', 'cancelled')",
            name="ck_makeup_classes_status",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
            name="fk_makeup_classes_tenant_offering",
        ),
        Index(
            "ix_makeup_classes_tenant_date",
            "tenant_id",
            "class_date",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    course_offering_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room: Mapped[str | None] = mapped_column(String(80))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="scheduled", server_default="scheduled"
    )


class Exam(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "exams"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_exams_tenant_id_id"),
        CheckConstraint("end_time > start_time", name="ck_exams_time_range"),
        CheckConstraint(
            "exam_type IN ('mid_term', 'final_term')",
            name="ck_exams_exam_type",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
            name="fk_exams_tenant_offering",
        ),
        Index("ix_exams_tenant_offering_type", "tenant_id", "course_offering_id", "exam_type"),
        UniqueConstraint(
            "tenant_id",
            "course_offering_id",
            "exam_type",
            name="uq_exams_tenant_offering_type",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    course_offering_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room: Mapped[str | None] = mapped_column(String(80))
    exam_type: Mapped[str] = mapped_column(String(20), nullable=False)
