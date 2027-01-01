"""Add tester assignment metadata to run cases."""
from alembic import op
import sqlalchemy as sa

revision = "v19"
down_revision = "v18"


def upgrade():
    op.add_column("test_run_cases", sa.Column("assigned_to_id", sa.Integer(), sa.ForeignKey("users.id")))
    op.add_column("test_run_cases", sa.Column("assigned_by_id", sa.Integer(), sa.ForeignKey("users.id")))
    op.add_column("test_run_cases", sa.Column("assigned_at", sa.String()))
    op.create_index("ix_test_run_cases_assigned_to_id", "test_run_cases", ["assigned_to_id"])
    op.create_index("ix_test_run_cases_assigned_by_id", "test_run_cases", ["assigned_by_id"])


def downgrade():
    op.drop_index("ix_test_run_cases_assigned_by_id", table_name="test_run_cases")
    op.drop_index("ix_test_run_cases_assigned_to_id", table_name="test_run_cases")
    op.drop_column("test_run_cases", "assigned_at")
    op.drop_column("test_run_cases", "assigned_by_id")
    op.drop_column("test_run_cases", "assigned_to_id")
