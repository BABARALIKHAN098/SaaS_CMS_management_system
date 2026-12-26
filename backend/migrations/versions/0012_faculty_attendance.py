"""Per-meeting roll calls. Legacy marks retain daily uniqueness."""

import sqlalchemy as sa
from alembic import op

revision = "0012_faculty_attendance"
down_revision = "0011_faculty_foundation"


def common():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        *[
            sa.Column(
                name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
            )
            for name in ("created_at", "updated_at")
        ],
    ]


def link(field, table):
    return sa.ForeignKeyConstraint(["tenant_id", field], [table + ".tenant_id", table + ".id"])


def restore_sqlite_upload_limit():
    # SQLite batch changes rebuild tenants and discard the triggers from 0004.
    if op.get_bind().dialect.name != "sqlite":
        return
    for suffix, event in (("insert", "INSERT"), ("update", "UPDATE OF submission_upload_limit_mb")):
        op.execute(f"""
            CREATE TRIGGER IF NOT EXISTS ck_tenants_submission_upload_limit_mb_{suffix}
            BEFORE {event} ON tenants
            WHEN NEW.submission_upload_limit_mb NOT BETWEEN 10 AND 20
            BEGIN
                SELECT RAISE(ABORT, 'submission_upload_limit_mb must be between 10 and 20');
            END
        """)


def upgrade():
    with op.batch_alter_table("tenants") as b:
        for key, name in [
            ("attendance_edit_window_hours", "ck_edit_hours"),
            ("attendance_auto_absent_after_hours", "ck_absent_hours"),
        ]:
            b.add_column(sa.Column(key, sa.Integer(), nullable=False, server_default="24"))
            b.create_check_constraint(name, key + " BETWEEN 1 AND 168")
        b.add_column(
            sa.Column(
                "attendance_enabled_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            )
        )
    restore_sqlite_upload_limit()
    op.add_column("enrollments", sa.Column("ended_at", sa.DateTime(timezone=True)))
    op.create_table(
        "attendance_sessions",
        *common(),
        sa.Column("course_offering_id", sa.Uuid(), nullable=False),
        sa.Column("class_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        *[
            sa.Column(
                kind + "_id",
                sa.Uuid(),
                sa.Computed(f"CASE WHEN kind='{kind}' THEN source_id END", persisted=True),
            )
            for kind in ("regular", "makeup")
        ],
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("submitted_by_faculty_id", sa.Uuid()),
        *[
            sa.Column(name, sa.DateTime(timezone=True))
            for name in ("submitted_at", "locked_at", "edit_until")
        ],
        sa.Column("version", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("tenant_id", "id"),
        sa.UniqueConstraint(
            "tenant_id", "id", "course_offering_id", "class_date", name="uq_roll_date"
        ),
        sa.UniqueConstraint(
            "tenant_id", "course_offering_id", "class_date", "start_time", name="uq_roll_slot"
        ),
        sa.CheckConstraint("kind IN ('regular','makeup')", name="ck_roll_kind"),
        sa.CheckConstraint(
            "status IN ('open','submitted','locked','auto_absent')", name="ck_roll_status"
        ),
        sa.CheckConstraint("end_time > start_time", name="ck_roll_times"),
        link("course_offering_id", "course_offerings"),
        link("submitted_by_faculty_id", "faculty_profiles"),
        link("regular_id", "class_sessions"),
        link("makeup_id", "makeup_classes"),
    )
    with op.batch_alter_table("attendance_records") as b:
        b.drop_constraint("uq_attendance_enrollment_date", type_="unique")
        b.add_column(sa.Column("attendance_session_id", sa.Uuid()))
        b.add_column(sa.Column("course_offering_id", sa.Uuid()))
        b.add_column(sa.Column("marked_by", sa.String(36)))
        b.add_column(sa.Column("marked_at", sa.DateTime(timezone=True)))
        b.add_column(sa.Column("source", sa.String(20)))
        b.create_unique_constraint(
            "uq_mark_session", ["tenant_id", "enrollment_id", "attendance_session_id"]
        )
        b.create_foreign_key(
            "fk_mark_session",
            "attendance_sessions",
            ["tenant_id", "attendance_session_id", "course_offering_id", "class_date"],
            ["tenant_id", "id", "course_offering_id", "class_date"],
        )
        b.create_foreign_key(
            "fk_mark_offering",
            "enrollments",
            ["tenant_id", "enrollment_id", "course_offering_id"],
            ["tenant_id", "id", "course_offering_id"],
        )
        b.create_check_constraint(
            "ck_mark_origin",
            (
                "(attendance_session_id IS NULL AND source IS NULL AND course_offering_id IS "
                "NULL AND marked_by IS NULL AND marked_at IS NULL) OR (attendance_session_id IS"
                " NOT NULL AND course_offering_id IS NOT NULL AND marked_by IS NOT NULL AND "
                "marked_at IS NOT NULL AND source IS NOT NULL AND ((source='faculty' AND "
                "marked_by!='system') OR (source='auto_absent' AND marked_by='system' AND "
                "status='absent')))"
            ),
        )
    where = sa.text("attendance_session_id IS NULL")
    op.create_index(
        "uq_legacy_mark",
        "attendance_records",
        ["tenant_id", "enrollment_id", "class_date"],
        unique=True,
        sqlite_where=where,
        postgresql_where=where,
    )
    op.create_table(
        "attendance_audit_log",
        *common(),
        sa.Column("attendance_session_id", sa.Uuid(), nullable=False),
        sa.Column("attendance_record_id", sa.Uuid()),
        sa.Column("user_id", sa.Uuid()),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("previous_status", sa.String(20)),
        sa.Column("new_status", sa.String(20)),
        sa.Column("ip_address", sa.String(45)),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        link("attendance_session_id", "attendance_sessions"),
        link("attendance_record_id", "attendance_records"),
        link("user_id", "users"),
        sa.CheckConstraint(
            "action IN ('submit','correct','auto_absent','lock')", name="ck_roll_action"
        ),
        sa.CheckConstraint(
            "previous_status IN ('present','late','absent','leave')", name="ck_roll_previous"
        ),
        sa.CheckConstraint("new_status IN ('present','late','absent','leave')", name="ck_roll_new"),
    )


def downgrade():
    op.drop_table("attendance_audit_log")
    op.drop_index("uq_legacy_mark", table_name="attendance_records")
    with op.batch_alter_table("attendance_records") as b:
        b.drop_constraint("ck_mark_origin", type_="check")
        b.drop_constraint("fk_mark_session", type_="foreignkey")
        b.drop_constraint("fk_mark_offering", type_="foreignkey")
        b.drop_constraint("uq_mark_session", type_="unique")
        for col in (
            "attendance_session_id",
            "course_offering_id",
            "marked_by",
            "marked_at",
            "source",
        ):
            b.drop_column(col)
        b.create_unique_constraint(
            "uq_attendance_enrollment_date", ["tenant_id", "enrollment_id", "class_date"]
        )
    op.drop_table("attendance_sessions")
    op.drop_column("enrollments", "ended_at")
    with op.batch_alter_table("tenants") as b:
        b.drop_constraint("ck_edit_hours", type_="check")
        b.drop_constraint("ck_absent_hours", type_="check")
        for key in (
            "attendance_edit_window_hours",
            "attendance_auto_absent_after_hours",
            "attendance_enabled_at",
        ):
            b.drop_column(key)
    restore_sqlite_upload_limit()
