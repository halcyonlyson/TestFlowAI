"""Add project environments and run environment snapshots."""
from alembic import op
import sqlalchemy as sa

revision = "v21"
down_revision = "v20"


def upgrade():
    op.create_table(
        "environments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("base_url", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.Column("version_id", sa.Integer(), nullable=False),
        sa.UniqueConstraint("project_id", "name"),
        sa.CheckConstraint("kind IN ('DEV','TEST','STAGING','PROD')"),
    )
    op.create_index("ix_environments_project_id", "environments", ["project_id"])
    op.create_index("ix_environments_created_by_id", "environments", ["created_by_id"])
    op.add_column("test_runs", sa.Column("environment_id", sa.Integer(), sa.ForeignKey("environments.id")))
    op.add_column("test_runs", sa.Column("environment_snapshot", sa.JSON()))
    op.create_index("ix_test_runs_environment_id", "test_runs", ["environment_id"])


def downgrade():
    op.drop_index("ix_test_runs_environment_id", table_name="test_runs")
    op.drop_column("test_runs", "environment_snapshot")
    op.drop_column("test_runs", "environment_id")
    op.drop_index("ix_environments_created_by_id", table_name="environments")
    op.drop_index("ix_environments_project_id", table_name="environments")
    op.drop_table("environments")
