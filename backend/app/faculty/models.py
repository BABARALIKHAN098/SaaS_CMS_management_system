from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class FacultyProfile(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "faculty_profiles"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("user_id"),
        UniqueConstraint("tenant_id", "employee_number"),
        CheckConstraint("status IN ('active','on_leave','left')", name="ck_faculty_status"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
    )
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    user_id: Mapped[UUID]
    employee_number: Mapped[str] = mapped_column(String(60))
    full_name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(40))
    department_name: Mapped[str] = mapped_column(String(160))
    designation: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20))


class Instructor(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "course_offering_instructors"
    __table_args__ = (
        UniqueConstraint("tenant_id", "course_offering_id", "faculty_id"),
        CheckConstraint("role IN ('primary','assistant')", name="ck_instructor_role"),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "faculty_id"], ["faculty_profiles.tenant_id", "faculty_profiles.id"]
        ),
    )
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    course_offering_id: Mapped[UUID]
    faculty_id: Mapped[UUID]
    role: Mapped[str] = mapped_column(String(20))
