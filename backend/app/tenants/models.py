from sqlalchemy import CheckConstraint, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class Tenant(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "tenants"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_tenants_slug"),
        CheckConstraint("status IN ('active', 'suspended')", name="ck_tenants_status"),
        CheckConstraint(
            "submission_upload_limit_mb BETWEEN 10 AND 20",
            name="ck_tenants_submission_upload_limit_mb",
        ),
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
