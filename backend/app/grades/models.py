from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class GradeScale(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "grade_scale"
    __table_args__ = (
        UniqueConstraint("tenant_id", "minimum_percentage"),
        CheckConstraint("minimum_percentage BETWEEN 0 AND 100"),
        CheckConstraint("grade_points >= 0"),
    )

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    minimum_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    letter_grade: Mapped[str] = mapped_column(String(8))
    grade_points: Mapped[Decimal] = mapped_column(Numeric(6, 3))
    failed: Mapped[bool]


class CourseResult(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "course_results"
    __table_args__ = (
        UniqueConstraint("tenant_id", "enrollment_id"),
        ForeignKeyConstraint(
            ["tenant_id", "enrollment_id"], ["enrollments.tenant_id", "enrollments.id"]
        ),
        CheckConstraint("total BETWEEN 0 AND 100"),
        CheckConstraint("grade_points >= 0"),
        CheckConstraint("semester_number > 0"),
    )

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    enrollment_id: Mapped[UUID] = mapped_column(Uuid)
    total: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    letter_grade: Mapped[str] = mapped_column(String(8))
    grade_points: Mapped[Decimal] = mapped_column(Numeric(6, 3))
    semester_number: Mapped[int]
    failed: Mapped[bool]
    published: Mapped[bool] = mapped_column(default=False, server_default=false())


class Assessment(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "assessments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", "course_offering_id"),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        CheckConstraint("total_marks > 0"),
        CheckConstraint("weight BETWEEN 0 AND 100"),
    )

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    course_offering_id: Mapped[UUID] = mapped_column(Uuid)
    published: Mapped[bool] = mapped_column(default=False, server_default=false())
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(80))
    total_marks: Mapped[Decimal] = mapped_column(Numeric(9, 2))
    weight: Mapped[Decimal] = mapped_column(Numeric(5, 2))


class AssessmentResult(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "assessment_results"
    __table_args__ = (
        UniqueConstraint("tenant_id", "enrollment_id", "assessment_id"),
        ForeignKeyConstraint(
            ["tenant_id", "assessment_id", "course_offering_id"],
            ["assessments.tenant_id", "assessments.id", "assessments.course_offering_id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "enrollment_id", "course_offering_id"],
            ["enrollments.tenant_id", "enrollments.id", "enrollments.course_offering_id"],
        ),
        CheckConstraint("marks_obtained >= 0"),
        CheckConstraint("absent = (marks_obtained IS NULL)", name="ck_assessment_absence"),
    )

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"))
    course_offering_id: Mapped[UUID] = mapped_column(Uuid)
    enrollment_id: Mapped[UUID] = mapped_column(Uuid)
    assessment_id: Mapped[UUID] = mapped_column(Uuid)
    absent: Mapped[bool] = mapped_column(default=False, server_default=false())
    marks_obtained: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    published: Mapped[bool] = mapped_column(default=False, server_default=false())
