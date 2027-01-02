"""Faculty grading, publication and explicit absence."""

import sqlalchemy as sa
from alembic import op

revision = "0013_faculty_grading"
down_revision = "0012_faculty_attendance"
marks = sa.Numeric(9, 2)
time = sa.DateTime(timezone=True)


def flag(name):
    return sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.false())


def upgrade():
    op.add_column("assessments", flag("published"))
    with op.batch_alter_table("assessment_results") as b:
        if op.get_bind().dialect.name == "sqlite":
            b.create_check_constraint("ck_result_nonnegative", "marks_obtained>=0")
        b.add_column(flag("absent"))
        b.alter_column("marks_obtained", existing_type=marks, nullable=True)
        b.create_check_constraint("ck_assessment_absence", "absent = (marks_obtained IS NULL)")
    op.execute("""UPDATE assessments SET published=true WHERE EXISTS (
        SELECT 1 FROM assessment_results r WHERE r.assessment_id=assessments.id AND r.published
    ) AND NOT EXISTS (SELECT 1 FROM assessment_results r
        WHERE r.assessment_id=assessments.id AND NOT r.published)""")
    with op.batch_alter_table("assignments") as b:
        b.alter_column("total_marks", existing_type=sa.Integer(), type_=marks)
        b.add_column(sa.Column("status", sa.String(16), nullable=False, server_default="published"))
        b.add_column(sa.Column("published_at", time))
        b.add_column(sa.Column("created_by_faculty_id", sa.Uuid()))
        b.add_column(sa.Column("assessment_id", sa.Uuid()))
        b.create_check_constraint("ck_assignment_state", "status IN ('draft','published','closed')")
        b.create_foreign_key(
            "fk_assignment_creator",
            "faculty_profiles",
            ["tenant_id", "created_by_faculty_id"],
            ["tenant_id", "id"],
        )
        b.create_foreign_key(
            "fk_assignment_exam",
            "assessments",
            ["tenant_id", "assessment_id", "course_offering_id"],
            ["tenant_id", "id", "course_offering_id"],
        )
        b.create_unique_constraint("uq_assignment_exam", ["tenant_id", "assessment_id"])
    op.execute("UPDATE assignments SET published_at=created_at")
    with op.batch_alter_table("submissions") as b:
        b.add_column(sa.Column("graded_by_faculty_id", sa.Uuid()))
        b.add_column(sa.Column("graded_at", time))
        b.add_column(sa.Column("marks_obtained", marks))
        b.add_column(sa.Column("feedback", sa.String(2000)))
        b.add_column(flag("grade_published"))
        b.create_foreign_key(
            "fk_submission_grader",
            "faculty_profiles",
            ["tenant_id", "graded_by_faculty_id"],
            ["tenant_id", "id"],
        )
        b.create_check_constraint("ck_submission_marks", "marks_obtained>=0")
        b.create_check_constraint("ck_submission_feedback", "length(feedback)<=2000")
    op.execute("UPDATE submissions SET grade_published=true WHERE status='graded'")
    op.create_table(
        "grading_audit_log",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("faculty_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("target_type", sa.String(40), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("previous_marks", marks),
        sa.Column("new_marks", marks),
        sa.Column("reason", sa.String(500)),
        sa.Column("ip_address", sa.String(64)),
        *[
            sa.Column(n, time, nullable=False, server_default=sa.func.now())
            for n in ("created_at", "updated_at")
        ],
        sa.ForeignKeyConstraint(
            ["tenant_id", "faculty_id"], ["faculty_profiles.tenant_id", "faculty_profiles.id"]
        ),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""CREATE FUNCTION protect_awarded_marks() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF TG_TABLE_NAME='assignments' THEN
            IF EXISTS (SELECT FROM submissions WHERE tenant_id=NEW.tenant_id
              AND assignment_id=NEW.id AND marks_obtained>NEW.total_marks) THEN
              RAISE EXCEPTION 'total below awarded mark' USING ERRCODE='23514';
            END IF;
          ELSIF NEW.marks_obtained > (SELECT total_marks FROM assignments
            WHERE tenant_id=NEW.tenant_id AND id=NEW.assignment_id FOR UPDATE) THEN
            RAISE EXCEPTION 'mark above total' USING ERRCODE='23514';
          END IF;
          RETURN NEW;
        END $$""")
        op.execute("""CREATE TRIGGER assignment_limit BEFORE UPDATE OF total_marks ON assignments
            FOR EACH ROW EXECUTE FUNCTION protect_awarded_marks()""")
        op.execute("""CREATE TRIGGER submission_limit BEFORE INSERT OR UPDATE ON submissions
            FOR EACH ROW EXECUTE FUNCTION protect_awarded_marks()""")


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER assignment_limit ON assignments")
        op.execute("DROP TRIGGER submission_limit ON submissions")
        op.execute("DROP FUNCTION protect_awarded_marks()")
    op.drop_table("grading_audit_log")
    with op.batch_alter_table("submissions") as b:
        b.drop_constraint("fk_submission_grader", type_="foreignkey")
        for name in ("ck_submission_marks", "ck_submission_feedback"):
            b.drop_constraint(name, type_="check")
        for field in (
            "graded_by_faculty_id",
            "graded_at",
            "marks_obtained",
            "feedback",
            "grade_published",
        ):
            b.drop_column(field)
    with op.batch_alter_table("assignments") as b:
        b.drop_constraint("fk_assignment_creator", type_="foreignkey")
        b.drop_constraint("fk_assignment_exam", type_="foreignkey")
        b.drop_constraint("uq_assignment_exam", type_="unique")
        b.drop_constraint("ck_assignment_state", type_="check")
        for field in ("status", "published_at", "created_by_faculty_id", "assessment_id"):
            b.drop_column(field)
        b.alter_column("total_marks", existing_type=marks, type_=sa.Integer())
    with op.batch_alter_table("assessment_results") as b:
        b.drop_constraint("ck_assessment_absence", type_="check")
        b.drop_column("absent")
        b.alter_column("marks_obtained", existing_type=marks, nullable=False)
    op.drop_column("assessments", "published")
