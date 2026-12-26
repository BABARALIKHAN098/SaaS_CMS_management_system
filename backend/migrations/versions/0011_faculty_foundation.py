import sqlalchemy as sa
from alembic import op

revision = "0011_faculty_foundation"
down_revision = "0010_student_features"


def roles(values):
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("ck_users_role", type_="check")
        batch.create_check_constraint("ck_users_role", f"role IN ({values})")


def upgrade():
    roles("'student','faculty'")

    op.create_table(
        "faculty_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        *[
            sa.Column(k, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())
            for k in ("created_at", "updated_at")
        ],
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("employee_number", sa.String(60), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("phone", sa.String(40), nullable=True),
        sa.Column("department_name", sa.String(160), nullable=False),
        sa.Column("designation", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.UniqueConstraint("tenant_id", "id"),
        sa.UniqueConstraint("user_id"),
        sa.UniqueConstraint("tenant_id", "employee_number"),
        sa.CheckConstraint("status IN ('active','on_leave','left')", name="ck_faculty_status"),
        sa.ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
    )

    op.create_table(
        "course_offering_instructors",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        *[
            sa.Column(k, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())
            for k in ("created_at", "updated_at")
        ],
        sa.Column("course_offering_id", sa.Uuid(), nullable=False),
        sa.Column("faculty_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.UniqueConstraint("tenant_id", "course_offering_id", "faculty_id"),
        sa.CheckConstraint("role IN ('primary','assistant')", name="ck_instructor_role"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "course_offering_id"],
            ["course_offerings.tenant_id", "course_offerings.id"],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "faculty_id"], ["faculty_profiles.tenant_id", "faculty_profiles.id"]
        ),
    )


def downgrade():
    op.drop_table("course_offering_instructors")
    op.drop_table("faculty_profiles")
    roles("'student'")
