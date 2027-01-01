"""Add project test suites and snapshot-based test runs."""
from alembic import op
import sqlalchemy as sa

revision = "v18"
down_revision = "v17"


def upgrade():
    op.create_table(
        "test_suites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
    )
    op.create_index("ix_test_suites_project_id", "test_suites", ["project_id"])
    op.create_index("ix_test_suites_created_by_id", "test_suites", ["created_by_id"])
    op.create_table(
        "test_suite_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("suite_id", sa.Integer(), sa.ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_case_id", sa.Integer(), sa.ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("added_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("added_at", sa.String(), nullable=False),
        sa.UniqueConstraint("suite_id", "test_case_id"),
    )
    op.create_index("ix_test_suite_cases_suite_id", "test_suite_cases", ["suite_id"])
    op.create_index("ix_test_suite_cases_test_case_id", "test_suite_cases", ["test_case_id"])
    op.create_index("ix_test_suite_cases_added_by_id", "test_suite_cases", ["added_by_id"])
    op.create_table(
        "test_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("suite_id", sa.Integer(), sa.ForeignKey("test_suites.id")),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="PLANNED"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint("status IN ('PLANNED','RUNNING','COMPLETED','CANCELLED')"),
    )
    op.create_index("ix_test_runs_project_id", "test_runs", ["project_id"])
    op.create_index("ix_test_runs_suite_id", "test_runs", ["suite_id"])
    op.create_index("ix_test_runs_created_by_id", "test_runs", ["created_by_id"])
    op.create_table(
        "test_run_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("run_id", sa.Integer(), sa.ForeignKey("test_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_case_id", sa.Integer(), sa.ForeignKey("test_cases.id"), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("result", sa.String(), nullable=False, server_default="NOT_RUN"),
        sa.Column("execution_id", sa.Integer(), sa.ForeignKey("executions.id")),
        sa.Column("recorded_by_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("recorded_at", sa.String()),
        sa.UniqueConstraint("run_id", "test_case_id"),
        sa.CheckConstraint("result IN ('NOT_RUN','PASS','FAIL','BLOCKED')"),
    )
    for name, table, columns in (
        ("ix_test_run_cases_run_id", "test_run_cases", ["run_id"]),
        ("ix_test_run_cases_test_case_id", "test_run_cases", ["test_case_id"]),
        ("ix_test_run_cases_execution_id", "test_run_cases", ["execution_id"]),
        ("ix_test_run_cases_recorded_by_id", "test_run_cases", ["recorded_by_id"]),
    ):
        op.create_index(name, table, columns)


def downgrade():
    for name in ("ix_test_run_cases_recorded_by_id", "ix_test_run_cases_execution_id",
                 "ix_test_run_cases_test_case_id", "ix_test_run_cases_run_id"):
        op.drop_index(name, table_name="test_run_cases")
    op.drop_table("test_run_cases")
    for name in ("ix_test_runs_created_by_id", "ix_test_runs_suite_id", "ix_test_runs_project_id"):
        op.drop_index(name, table_name="test_runs")
    op.drop_table("test_runs")
    for name in ("ix_test_suite_cases_added_by_id", "ix_test_suite_cases_test_case_id", "ix_test_suite_cases_suite_id"):
        op.drop_index(name, table_name="test_suite_cases")
    op.drop_table("test_suite_cases")
    for name in ("ix_test_suites_created_by_id", "ix_test_suites_project_id"):
        op.drop_index(name, table_name="test_suites")
    op.drop_table("test_suites")
