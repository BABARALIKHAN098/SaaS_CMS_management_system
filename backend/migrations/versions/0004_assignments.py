"""Add assignments and PDF submissions."""

import sqlalchemy as sa
from alembic import op

revision = "0004_assignments"
down_revision = "0003_timetable_datesheet"
branch_labels = None
depends_on = None

uuid = sa.Uuid()


def upgrade() -> None:
    op.add_column(
        "tenants",
        sa.Column("submission_upload_limit_mb", sa.Integer(), server_default="10", nullable=False),
    )
    if op.get_bind().dialect.name == "sqlite":
        op.execute(
            """
            CREATE TRIGGER ck_tenants_submission_upload_limit_mb_insert
            BEFORE INSERT ON tenants
            WHEN NEW.submission_upload_limit_mb NOT BETWEEN 10 AND 20
            BEGIN
                SELECT RAISE(ABORT, 'submission_upload_limit_mb must be between 10 and 20');
            END
            """
        )
        op.execute(
            """
            CREATE TRIGGER ck_tenants_submission_upload_limit_mb_update
            BEFORE UPDATE OF submission_upload_limit_mb ON tenants
            WHEN NEW.submission_upload_limit_mb NOT BETWEEN 10 AND 20
            BEGIN
                SELECT RAISE(ABORT, 'submission_upload_limit_mb must be between 10 and 20');
            END
            """
        )
    else:
        op.create_check_constraint(
            "ck_tenants_submission_upload_limit_mb",
            "tenants",
            "submission_upload_limit_mb BETWEEN 10 AND 20",
        )
    op.create_index(
        "uq_enrollments_tenant_id_offering",
        "enrollments",
        ["tenant_id", "id", "course_offering_id"],
        unique=True,
    )
    op.create_table(
        "assignments",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("tenant_id", uuid, sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("course_offering_id", uuid, nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column(
            "assignment_type", sa.String(20), server_default="assignment", nullable=False
        ),
        sa.Column("total_marks", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("availability", sa.String(255), nullable=False),
        sa.Column("brief_file_name", sa.String(255)),
        sa.Column("brief_content", sa.LargeBinary()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_assignments_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id",
            "id",
            "course_offering_id",
            name="uq_assignments_tenant_id_offering",
        ),
        sa.CheckConstraint("total_marks > 0", name="ck_assignments_total_marks"),
        sa.CheckConstraint("deadline_at > starts_at", name="ck_assignments_time_range"),
        sa.CheckConstraint(
            "assignment_type IN ('assignment', 'quiz', 'project')",
            name="ck_assignments_type",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
            name="fk_assignments_tenant_offering",
        ),
    )
    op.create_index("ix_assignments_tenant_id", "assignments", ["tenant_id"])
    op.create_index(
        "ix_assignments_tenant_offering_deadline",
        "assignments",
        ["tenant_id", "course_offering_id", "deadline_at"],
    )
    op.create_table(
        "submissions",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("tenant_id", uuid, sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("assignment_id", uuid, nullable=False),
        sa.Column("enrollment_id", uuid, nullable=False),
        sa.Column("course_offering_id", uuid, nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("file_content", sa.LargeBinary(), nullable=False),
        sa.Column("status", sa.String(20), server_default="submitted", nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_submissions_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id",
            "assignment_id",
            "enrollment_id",
            name="uq_submissions_tenant_assignment_enrollment",
        ),
        sa.CheckConstraint(
            "status IN ('submitted', 'graded')", name="ck_submissions_status"
        ),
        sa.CheckConstraint("file_size > 0", name="ck_submissions_file_size"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "assignment_id", "course_offering_id"],
            ["assignments.tenant_id", "assignments.id", "assignments.course_offering_id"],
            name="fk_submissions_tenant_assignment_offering",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "enrollment_id", "course_offering_id"],
            ["enrollments.tenant_id", "enrollments.id", "enrollments.course_offering_id"],
            name="fk_submissions_tenant_enrollment_offering",
        ),
    )
    op.create_index("ix_submissions_tenant_id", "submissions", ["tenant_id"])


def downgrade() -> None:
    op.drop_index("ix_submissions_tenant_id", table_name="submissions")
    op.drop_table("submissions")
    op.drop_index("ix_assignments_tenant_offering_deadline", table_name="assignments")
    op.drop_index("ix_assignments_tenant_id", table_name="assignments")
    op.drop_table("assignments")
    op.drop_index("uq_enrollments_tenant_id_offering", table_name="enrollments")
    if op.get_bind().dialect.name == "sqlite":
        op.execute("DROP TRIGGER ck_tenants_submission_upload_limit_mb_insert")
        op.execute("DROP TRIGGER ck_tenants_submission_upload_limit_mb_update")
        op.drop_column("tenants", "submission_upload_limit_mb")
    else:
        op.drop_constraint("ck_tenants_submission_upload_limit_mb", "tenants", type_="check")
        op.drop_column("tenants", "submission_upload_limit_mb")
