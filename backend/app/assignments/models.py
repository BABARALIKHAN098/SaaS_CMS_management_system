from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class Assignment(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "assignments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_assignments_tenant_id_id"),
        UniqueConstraint(
            "tenant_id", "id", "course_offering_id", name="uq_assignments_tenant_id_offering"
        ),
        CheckConstraint("total_marks > 0", name="ck_assignments_total_marks"),
        CheckConstraint("deadline_at > starts_at", name="ck_assignments_time_range"),
        CheckConstraint(
            "assignment_type IN ('assignment', 'quiz', 'project')",
            name="ck_assignments_type",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
            name="fk_assignments_tenant_offering",
        ),
        Index(
            "ix_assignments_tenant_offering_deadline",
            "tenant_id",
            "course_offering_id",
            "deadline_at",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    course_offering_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    assignment_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="assignment", server_default="assignment"
    )
    total_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    availability: Mapped[str] = mapped_column(String(255), nullable=False)
    brief_file_name: Mapped[str | None] = mapped_column(String(255))
    brief_content: Mapped[bytes | None] = mapped_column(LargeBinary)


class Submission(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_submissions_tenant_id_id"),
        UniqueConstraint(
            "tenant_id",
            "assignment_id",
            "enrollment_id",
            name="uq_submissions_tenant_assignment_enrollment",
        ),
        CheckConstraint("status IN ('submitted', 'graded')", name="ck_submissions_status"),
        CheckConstraint("file_size > 0", name="ck_submissions_file_size"),
        ForeignKeyConstraint(
            ["tenant_id", "assignment_id", "course_offering_id"],
            ["assignments.tenant_id", "assignments.id", "assignments.course_offering_id"],
            name="fk_submissions_tenant_assignment_offering",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "enrollment_id", "course_offering_id"],
            ["enrollments.tenant_id", "enrollments.id", "enrollments.course_offering_id"],
            name="fk_submissions_tenant_enrollment_offering",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    assignment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    enrollment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    course_offering_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="submitted", server_default="submitted"
    )
