from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class Assignment(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint("status IN ('draft','published','closed')", name="ck_assignment_state"),
        ForeignKeyConstraint(
            ["tenant_id", "created_by_faculty_id"],
            ["faculty_profiles.tenant_id", "faculty_profiles.id"],
            name="fk_assignment_creator",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "assessment_id", "course_offering_id"],
            ["assessments.tenant_id", "assessments.id", "assessments.course_offering_id"],
            name="fk_assignment_exam",
        ),
        UniqueConstraint("tenant_id", "assessment_id", name="uq_assignment_exam"),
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
    total_marks: Mapped[Decimal] = mapped_column(Numeric(9, 2))
    status: Mapped[str] = mapped_column(String(16), default="published", server_default="published")
    created_by_faculty_id: Mapped[UUID | None]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assessment_id: Mapped[UUID | None]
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
        ForeignKeyConstraint(
            ["tenant_id", "graded_by_faculty_id"],
            ["faculty_profiles.tenant_id", "faculty_profiles.id"],
            name="fk_submission_grader",
        ),
        CheckConstraint("marks_obtained >= 0", name="ck_submission_marks"),
        CheckConstraint("length(feedback) <= 2000", name="ck_submission_feedback"),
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

    graded_by_faculty_id: Mapped[UUID | None]
    graded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    marks_obtained: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    feedback: Mapped[str | None] = mapped_column(String(2000))
    grade_published: Mapped[bool] = mapped_column(default=False, server_default=false())


class GradingAudit(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "grading_audit_log"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "faculty_id"], ["faculty_profiles.tenant_id", "faculty_profiles.id"]
        ),
    )
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    faculty_id: Mapped[UUID]
    action: Mapped[str] = mapped_column(String(50))
    target_type: Mapped[str] = mapped_column(String(40))
    target_id: Mapped[UUID]
    previous_marks: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    new_marks: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    reason: Mapped[str | None] = mapped_column(String(500))
    ip_address: Mapped[str | None] = mapped_column(String(64))
