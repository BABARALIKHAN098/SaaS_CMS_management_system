"""Create the initial tenant-aware Student Portal schema."""

import sqlalchemy as sa
from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

uuid = sa.Uuid()


def tenant_column() -> sa.Column:
    return sa.Column("tenant_id", uuid, sa.ForeignKey("tenants.id"), nullable=False)


def timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def create_tenant_owned_table(name: str, *columns, constraints=()) -> None:
    op.create_table(
        name,
        sa.Column("id", uuid, primary_key=True),
        tenant_column(),
        *columns,
        *timestamps(),
        *constraints,
        sa.UniqueConstraint("tenant_id", "id", name=f"uq_{name}_tenant_id_id"),
    )
    op.create_index(f"ix_{name}_tenant_id", name, ["tenant_id"])


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("primary_color", sa.String(7), nullable=False),
        sa.Column("logo_url", sa.String(2048)),
        sa.Column("login_background_url", sa.String(2048)),
        sa.Column("attendance_minimum_percent", sa.Integer(), nullable=False, server_default="75"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="UTC"),
        *timestamps(),
        sa.UniqueConstraint("slug", name="uq_tenants_slug"),
        sa.CheckConstraint("status IN ('active', 'suspended')", name="ck_tenants_status"),
    )

    create_tenant_owned_table(
        "users",
        sa.Column("username", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="student"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        constraints=(
            sa.UniqueConstraint("tenant_id", "username", name="uq_users_tenant_username"),
            sa.CheckConstraint("role IN ('student')", name="ck_users_role"),
        ),
    )
    create_tenant_owned_table(
        "programs",
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("department_name", sa.String(160), nullable=False),
        sa.Column("total_terms", sa.Integer(), nullable=False),
        constraints=(sa.UniqueConstraint("tenant_id", "code", name="uq_programs_tenant_code"),),
    )
    create_tenant_owned_table(
        "terms",
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "uq_terms_one_current_per_tenant",
        "terms",
        ["tenant_id"],
        unique=True,
        postgresql_where=sa.text("is_current IS TRUE"),
        sqlite_where=sa.text("is_current = 1"),
    )
    create_tenant_owned_table(
        "courses",
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("credit_hours", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text()),
        constraints=(sa.UniqueConstraint("tenant_id", "code", name="uq_courses_tenant_code"),),
    )
    create_tenant_owned_table(
        "students",
        sa.Column("user_id", uuid, nullable=False),
        sa.Column("registration_number", sa.String(80), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("phone", sa.String(40)),
        sa.Column("date_of_birth", sa.Date()),
        sa.Column("program_id", uuid, nullable=False),
        sa.Column("current_term_id", uuid, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("avatar_url", sa.String(2048)),
        constraints=(
            sa.UniqueConstraint("tenant_id", "user_id", name="uq_students_tenant_user"),
            sa.UniqueConstraint(
                "tenant_id", "registration_number", name="uq_students_tenant_registration"
            ),
            sa.CheckConstraint(
                "status IN ('active', 'inactive', 'graduated', 'suspended')",
                name="ck_students_status",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "user_id"], ["users.tenant_id", "users.id"],
                name="fk_students_tenant_user",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "program_id"], ["programs.tenant_id", "programs.id"],
                name="fk_students_tenant_program",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "current_term_id"], ["terms.tenant_id", "terms.id"],
                name="fk_students_tenant_current_term",
            ),
        ),
    )
    create_tenant_owned_table(
        "course_offerings",
        sa.Column("course_id", uuid, nullable=False),
        sa.Column("term_id", uuid, nullable=False),
        sa.Column("section", sa.String(20), nullable=False),
        sa.Column("instructor_name", sa.String(160), nullable=False),
        sa.Column("room", sa.String(80)),
        sa.Column("schedule_note", sa.String(255)),
        constraints=(
            sa.UniqueConstraint(
                "tenant_id", "course_id", "term_id", "section",
                name="uq_offerings_course_term_section",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "course_id"], ["courses.tenant_id", "courses.id"],
                name="fk_offerings_tenant_course",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "term_id"], ["terms.tenant_id", "terms.id"],
                name="fk_offerings_tenant_term",
            ),
        ),
    )
    create_tenant_owned_table(
        "enrollments",
        sa.Column("student_id", uuid, nullable=False),
        sa.Column("course_offering_id", uuid, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="enrolled"),
        sa.Column("enrolled_at", sa.DateTime(timezone=True), nullable=False),
        constraints=(
            sa.UniqueConstraint(
                "tenant_id", "student_id", "course_offering_id",
                name="uq_enrollments_student_offering",
            ),
            sa.CheckConstraint(
                "status IN ('enrolled', 'dropped', 'completed')", name="ck_enrollments_status"
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
                name="fk_enrollments_tenant_student",
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "course_offering_id"],
                ["course_offerings.tenant_id", "course_offerings.id"],
                name="fk_enrollments_tenant_offering",
            ),
        ),
    )
    create_tenant_owned_table(
        "attendance_records",
        sa.Column("enrollment_id", uuid, nullable=False),
        sa.Column("class_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("remarks", sa.Text()),
        constraints=(
            sa.UniqueConstraint(
                "tenant_id", "enrollment_id", "class_date",
                name="uq_attendance_enrollment_date",
            ),
            sa.CheckConstraint(
                "status IN ('present', 'absent', 'late', 'leave')", name="ck_attendance_status"
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "enrollment_id"], ["enrollments.tenant_id", "enrollments.id"],
                name="fk_attendance_tenant_enrollment",
            ),
        ),
    )
    op.create_index(
        "ix_attendance_tenant_enrollment", "attendance_records", ["tenant_id", "enrollment_id"]
    )
    create_tenant_owned_table(
        "refresh_tokens",
        sa.Column("user_id", uuid, nullable=False),
        sa.Column("token_hash", sa.String(255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("user_agent", sa.String(1024)),
        constraints=(
            sa.ForeignKeyConstraint(
                ["tenant_id", "user_id"], ["users.tenant_id", "users.id"],
                name="fk_refresh_tokens_tenant_user",
            ),
        ),
    )
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"])
    create_tenant_owned_table(
        "audit_logs",
        sa.Column("user_id", uuid),
        sa.Column("action", sa.String(120), nullable=False),
        sa.Column("resource", sa.String(120), nullable=False),
        sa.Column("resource_id", sa.String(120)),
        sa.Column("ip_address", sa.String(45)),
        constraints=(
            sa.ForeignKeyConstraint(
                ["tenant_id", "user_id"], ["users.tenant_id", "users.id"],
                name="fk_audit_logs_tenant_user",
            ),
        ),
    )
    op.create_index("ix_audit_logs_tenant_created_at", "audit_logs", ["tenant_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_tenant_created_at", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_refresh_tokens_token_hash", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_index("ix_attendance_tenant_enrollment", table_name="attendance_records")
    op.drop_table("attendance_records")
    op.drop_table("enrollments")
    op.drop_table("course_offerings")
    op.drop_table("students")
    op.drop_table("courses")
    op.drop_index("uq_terms_one_current_per_tenant", table_name="terms")
    op.drop_table("terms")
    op.drop_table("programs")
    op.drop_table("users")
    op.drop_table("tenants")
