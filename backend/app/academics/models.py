from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class Program(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "programs"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_programs_tenant_code"),
        UniqueConstraint("tenant_id", "id", name="uq_programs_tenant_id_id"),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    department_name: Mapped[str] = mapped_column(String(160), nullable=False)
    total_terms: Mapped[int] = mapped_column(Integer, nullable=False)


class Term(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "terms"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_terms_tenant_id_id"),
        Index(
            "uq_terms_one_current_per_tenant",
            "tenant_id",
            unique=True,
            postgresql_where=text("is_current IS TRUE"),
            sqlite_where=text("is_current = 1"),
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(nullable=False, default=False, server_default="false")


class Course(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_courses_tenant_code"),
        UniqueConstraint("tenant_id", "id", name="uq_courses_tenant_id_id"),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    credit_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)


class CourseOffering(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "course_offerings"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "course_id", "term_id", "section", name="uq_offerings_course_term_section"
        ),
        UniqueConstraint("tenant_id", "id", name="uq_course_offerings_tenant_id_id"),
        ForeignKeyConstraint(
            ["tenant_id", "course_id"],
            ["courses.tenant_id", "courses.id"],
            name="fk_offerings_tenant_course",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "term_id"],
            ["terms.tenant_id", "terms.id"],
            name="fk_offerings_tenant_term",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    course_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    term_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section: Mapped[str] = mapped_column(String(20), nullable=False)
    instructor_name: Mapped[str] = mapped_column(String(160), nullable=False)
    room: Mapped[str | None] = mapped_column(String(80))
    schedule_note: Mapped[str | None] = mapped_column(String(255))


class Enrollment(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "student_id", "course_offering_id", name="uq_enrollments_student_offering"
        ),
        UniqueConstraint("tenant_id", "id", name="uq_enrollments_tenant_id_id"),
        UniqueConstraint(
            "tenant_id", "id", "course_offering_id", name="uq_enrollments_tenant_id_offering"
        ),
        CheckConstraint(
            "status IN ('enrolled', 'dropped', 'completed')", name="ck_enrollments_status"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"],
            ["students.tenant_id", "students.id"],
            name="fk_enrollments_tenant_student",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
            name="fk_enrollments_tenant_offering",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    student_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    course_offering_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="enrolled", server_default="enrolled"
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Student(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_students_tenant_user"),
        UniqueConstraint(
            "tenant_id", "registration_number", name="uq_students_tenant_registration"
        ),
        UniqueConstraint("tenant_id", "id", name="uq_students_tenant_id_id"),
        CheckConstraint(
            "status IN ('active', 'inactive', 'graduated', 'suspended')",
            name="ck_students_status",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["users.tenant_id", "users.id"],
            name="fk_students_tenant_user",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "program_id"],
            ["programs.tenant_id", "programs.id"],
            name="fk_students_tenant_program",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "current_term_id"],
            ["terms.tenant_id", "terms.id"],
            name="fk_students_tenant_current_term",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    registration_number: Mapped[str] = mapped_column(String(80), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(40))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    program_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    current_term_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active"
    )
    avatar_url: Mapped[str | None] = mapped_column(String(2048))
    color_mode: Mapped[str | None] = mapped_column(String(5))
