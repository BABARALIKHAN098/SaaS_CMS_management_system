from datetime import date, datetime, time
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class AttendanceRecord(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "enrollment_id", "attendance_session_id", name="uq_mark_session"
        ),
        Index(
            "uq_legacy_mark",
            "tenant_id",
            "enrollment_id",
            "class_date",
            unique=True,
            sqlite_where=text("attendance_session_id IS NULL"),
            postgresql_where=text("attendance_session_id IS NULL"),
        ),
        ForeignKeyConstraint(
            ["tenant_id", "attendance_session_id", "course_offering_id", "class_date"],
            [
                "attendance_sessions.tenant_id",
                "attendance_sessions.id",
                "attendance_sessions.course_offering_id",
                "attendance_sessions.class_date",
            ],
            name="fk_mark_session",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "enrollment_id", "course_offering_id"],
            ["enrollments.tenant_id", "enrollments.id", "enrollments.course_offering_id"],
            name="fk_mark_offering",
        ),
        CheckConstraint(
            (
                "(attendance_session_id IS NULL AND source IS NULL AND course_offering_id IS "
                "NULL AND marked_by IS NULL AND marked_at IS NULL) OR (attendance_session_id IS"
                " NOT NULL AND course_offering_id IS NOT NULL AND marked_by IS NOT NULL AND "
                "marked_at IS NOT NULL AND source IS NOT NULL AND ((source='faculty' AND "
                "marked_by!='system') OR (source='auto_absent' AND marked_by='system' AND "
                "status='absent')))"
            ),
            name="ck_mark_origin",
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

    attendance_session_id: Mapped[UUID | None]
    course_offering_id: Mapped[UUID | None]
    marked_by: Mapped[str | None] = mapped_column(String(36))
    marked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str | None] = mapped_column(String(20))


class AttendanceSession(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "attendance_sessions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint(
            "tenant_id", "id", "course_offering_id", "class_date", name="uq_roll_date"
        ),
        UniqueConstraint(
            "tenant_id", "course_offering_id", "class_date", "start_time", name="uq_roll_slot"
        ),
        CheckConstraint("kind IN ('regular','makeup')", name="ck_roll_kind"),
        CheckConstraint(
            "status IN ('open','submitted','locked','auto_absent')", name="ck_roll_status"
        ),
        CheckConstraint("end_time > start_time", name="ck_roll_times"),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "submitted_by_faculty_id"],
            ["faculty_profiles.tenant_id", "faculty_profiles.id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "regular_id"], ["class_sessions.tenant_id", "class_sessions.id"]
        ),
        ForeignKeyConstraint(
            ["tenant_id", "makeup_id"], ["makeup_classes.tenant_id", "makeup_classes.id"]
        ),
    )
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    course_offering_id: Mapped[UUID]
    class_date: Mapped[date]
    start_time: Mapped[time]
    end_time: Mapped[time]
    kind: Mapped[str] = mapped_column(String(12))
    source_id: Mapped[UUID]
    regular_id: Mapped[UUID | None] = mapped_column(
        Computed("CASE WHEN kind='regular' THEN source_id END", persisted=True)
    )
    makeup_id: Mapped[UUID | None] = mapped_column(
        Computed("CASE WHEN kind='makeup' THEN source_id END", persisted=True)
    )
    status: Mapped[str] = mapped_column(String(20))
    submitted_by_faculty_id: Mapped[UUID | None]
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    edit_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(server_default="0")


class AttendanceAudit(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "attendance_audit_log"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "attendance_session_id"],
            ["attendance_sessions.tenant_id", "attendance_sessions.id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "attendance_record_id"],
            ["attendance_records.tenant_id", "attendance_records.id"],
        ),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
        CheckConstraint(
            "action IN ('submit','correct','auto_absent','lock')", name="ck_roll_action"
        ),
        CheckConstraint(
            "previous_status IN ('present','late','absent','leave')", name="ck_roll_previous"
        ),
        CheckConstraint("new_status IN ('present','late','absent','leave')", name="ck_roll_new"),
    )
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    attendance_session_id: Mapped[UUID]
    attendance_record_id: Mapped[UUID | None]
    user_id: Mapped[UUID | None]
    action: Mapped[str] = mapped_column(String(20))
    previous_status: Mapped[str | None] = mapped_column(String(20))
    new_status: Mapped[str | None] = mapped_column(String(20))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
