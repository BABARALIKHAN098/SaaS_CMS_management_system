"""Add syllabus, course materials, and online class sessions."""

import sqlalchemy as sa
from alembic import op

revision = "0009_course_resources"
down_revision = "0008_services"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course_syllabi",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("course_offering_id", sa.Uuid(), nullable=False),
        sa.Column("overview", sa.Text(), nullable=False),
        sa.Column("outcomes", sa.Text(), nullable=False),
        sa.Column("grading", sa.Text(), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "course_offering_id"),
    )
    op.create_table(
        "course_materials",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("course_offering_id", sa.Uuid(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("file_name", sa.String(length=220), nullable=True),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("file_content", sa.LargeBinary(), nullable=True),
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
            "(kind = 'pdf' AND file_content IS NOT NULL AND url IS NULL) OR "
            "(kind = 'link' AND url IS NOT NULL AND file_content IS NULL) OR "
            "(kind = 'folder' AND url IS NULL AND file_content IS NULL)",
            name="ck_course_materials_payload",
        ),
        sa.CheckConstraint("kind IN ('folder', 'link', 'pdf')", name="ck_course_materials_kind"),
        sa.CheckConstraint(
            "parent_id IS NULL OR parent_id <> id", name="ck_course_materials_parent"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "course_offering_id", "parent_id"],
            [
                "course_materials.tenant_id",
                "course_materials.course_offering_id",
                "course_materials.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "course_offering_id", "id"),
    )
    op.create_index(
        "ix_course_materials_offering",
        "course_materials",
        ["tenant_id", "course_offering_id", "parent_id"],
        unique=False,
    )
    op.create_table(
        "online_class_sessions",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("course_offering_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_online_sessions_offering_start",
        "online_class_sessions",
        ["tenant_id", "course_offering_id", "starts_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("online_class_sessions")
    op.drop_table("course_materials")
    op.drop_table("course_syllabi")
