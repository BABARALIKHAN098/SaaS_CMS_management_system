"""Create timetable and exam tables."""

import sqlalchemy as sa
from alembic import op

revision = "0003_timetable_datesheet"
down_revision = "0002_auth_lockout"
branch_labels = None
depends_on = None

uuid = sa.Uuid()


def create_tenant_owned_table(name: str, *columns, constraints=()) -> None:
    op.create_table(
        name,
        sa.Column("id", uuid, primary_key=True),
        sa.Column("tenant_id", uuid, sa.ForeignKey("tenants.id"), nullable=False),
        *columns,
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        *constraints,
        sa.UniqueConstraint("tenant_id", "id", name=f"uq_{name}_tenant_id_id"),
    )
    op.create_index(f"ix_{name}_tenant_id", name, ["tenant_id"])


def upgrade() -> None:
    create_tenant_owned_table(
        "class_sessions",
        sa.Column("course_offering_id", uuid, nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("room", sa.String(80)),
        constraints=(
            sa.UniqueConstraint(
                "tenant_id",
                "course_offering_id",
                "weekday",
                "start_time",
                name="uq_class_sessions_tenant_offering_weekday_start",
            ),
            sa.CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_class_sessions_weekday"),
            sa.CheckConstraint("end_time > start_time", name="ck_class_sessions_time_range"),
            sa.ForeignKeyConstraint(
                ["tenant_id", "course_offering_id"],
                ["course_offerings.tenant_id", "course_offerings.id"],
                name="fk_class_sessions_tenant_offering",
            ),
        ),
    )
    op.create_index(
        "ix_class_sessions_tenant_offering_weekday",
        "class_sessions",
        ["tenant_id", "course_offering_id", "weekday"],
    )

    create_tenant_owned_table(
        "makeup_classes",
        sa.Column("course_offering_id", uuid, nullable=False),
        sa.Column("class_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("room", sa.String(80)),
        sa.Column("reason", sa.Text()),
        sa.Column("status", sa.String(20), server_default="scheduled", nullable=False),
        constraints=(
            sa.CheckConstraint("end_time > start_time", name="ck_makeup_classes_time_range"),
            sa.CheckConstraint(
                "status IN ('scheduled', 'held', 'cancelled')",
                name="ck_makeup_classes_status",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "course_offering_id"],
                ["course_offerings.tenant_id", "course_offerings.id"],
                name="fk_makeup_classes_tenant_offering",
            ),
        ),
    )
    op.create_index("ix_makeup_classes_tenant_date", "makeup_classes", ["tenant_id", "class_date"])

    create_tenant_owned_table(
        "exams",
        sa.Column("course_offering_id", uuid, nullable=False),
        sa.Column("exam_type", sa.String(20), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("room", sa.String(80)),
        constraints=(
            sa.CheckConstraint("end_time > start_time", name="ck_exams_time_range"),
            sa.CheckConstraint(
                "exam_type IN ('mid_term', 'final_term')",
                name="ck_exams_exam_type",
            ),
            sa.UniqueConstraint(
                "tenant_id",
                "course_offering_id",
                "exam_type",
                name="uq_exams_tenant_offering_type",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "course_offering_id"],
                ["course_offerings.tenant_id", "course_offerings.id"],
                name="fk_exams_tenant_offering",
            ),
        ),
    )
    op.create_index(
        "ix_exams_tenant_offering_type",
        "exams",
        ["tenant_id", "course_offering_id", "exam_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_exams_tenant_offering_type", table_name="exams")
    op.drop_table("exams")
    op.drop_index("ix_makeup_classes_tenant_date", table_name="makeup_classes")
    op.drop_table("makeup_classes")
    op.drop_index("ix_class_sessions_tenant_offering_weekday", table_name="class_sessions")
    op.drop_index("ix_class_sessions_tenant_id", table_name="class_sessions")
    op.drop_table("class_sessions")
