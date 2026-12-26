from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class Tenant(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "tenants"
    __table_args__ = (
        CheckConstraint("attendance_edit_window_hours BETWEEN 1 AND 168", name="ck_edit_hours"),
        CheckConstraint(
            "attendance_auto_absent_after_hours BETWEEN 1 AND 168", name="ck_absent_hours"
        ),
        UniqueConstraint("slug", name="uq_tenants_slug"),
        CheckConstraint("status IN ('active', 'suspended')", name="ck_tenants_status"),
        CheckConstraint(
            "submission_upload_limit_mb BETWEEN 10 AND 20",
            name="ck_tenants_submission_upload_limit_mb",
        ),
    )

    attendance_edit_window_hours: Mapped[int] = mapped_column(server_default="24")
    attendance_auto_absent_after_hours: Mapped[int] = mapped_column(server_default="24")
    attendance_enabled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active"
    )
    primary_color: Mapped[str] = mapped_column(String(7), nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(2048))
    login_background_url: Mapped[str | None] = mapped_column(String(2048))
    attendance_minimum_percent: Mapped[int] = mapped_column(
        nullable=False, default=75, server_default="75"
    )
    submission_upload_limit_mb: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, server_default="10"
    )
    grade_comparison_minimum: Mapped[int] = mapped_column(default=5, server_default="5")
    timezone: Mapped[str] = mapped_column(
        String(64), nullable=False, default="UTC", server_default="UTC"
    )
