from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class CourseSyllabus(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "course_syllabi"
    __table_args__ = (
        UniqueConstraint("tenant_id", "course_offering_id"),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
    )

    tenant_id: Mapped[UUID]
    course_offering_id: Mapped[UUID]
    overview: Mapped[str] = mapped_column(Text)
    outcomes: Mapped[str] = mapped_column(Text)
    grading: Mapped[str] = mapped_column(Text)


class CourseMaterial(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "course_materials"
    __table_args__ = (
        UniqueConstraint("tenant_id", "course_offering_id", "id"),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id", "parent_id"],
            [
                "course_materials.tenant_id",
                "course_materials.course_offering_id",
                "course_materials.id",
            ],
        ),
        CheckConstraint("kind IN ('folder', 'link', 'pdf')", name="ck_course_materials_kind"),
        CheckConstraint("parent_id IS NULL OR parent_id <> id", name="ck_course_materials_parent"),
        CheckConstraint(
            "(kind = 'pdf' AND file_content IS NOT NULL AND url IS NULL) OR "
            "(kind = 'link' AND url IS NOT NULL AND file_content IS NULL) OR "
            "(kind = 'folder' AND url IS NULL AND file_content IS NULL)",
            name="ck_course_materials_payload",
        ),
        Index("ix_course_materials_offering", "tenant_id", "course_offering_id", "parent_id"),
    )

    tenant_id: Mapped[UUID]
    course_offering_id: Mapped[UUID]
    parent_id: Mapped[UUID | None]
    kind: Mapped[str] = mapped_column(String(8))
    title: Mapped[str] = mapped_column(String(180))
    file_name: Mapped[str | None] = mapped_column(String(220))
    url: Mapped[str | None] = mapped_column(String(2048))
    file_content: Mapped[bytes | None] = mapped_column(LargeBinary)


class OnlineSession(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "online_class_sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        Index("ix_online_sessions_offering_start", "tenant_id", "course_offering_id", "starts_at"),
    )

    tenant_id: Mapped[UUID]
    course_offering_id: Mapped[UUID]
    title: Mapped[str] = mapped_column(String(180))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    url: Mapped[str] = mapped_column(String(2048))
