"""Add academic calendar events and student theme preference."""

import sqlalchemy as sa
from alembic import op

revision = "0010_student_features"
down_revision = "0009_course_resources"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("students", sa.Column("color_mode", sa.String(length=5), nullable=True))
    op.create_table(
        "academic_calendar_events",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('term', 'holiday', 'registration', 'deadline')",
            name="ck_academic_calendar_category",
        ),
        sa.CheckConstraint("ends_on >= starts_on", name="ck_academic_calendar_range"),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_academic_calendar_tenant_start",
        "academic_calendar_events",
        ["tenant_id", "starts_on"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("academic_calendar_events")
    op.drop_column("students", "color_mode")
