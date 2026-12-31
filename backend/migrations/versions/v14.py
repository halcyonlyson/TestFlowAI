"""Project allowlists, reviewed API configuration and immutable run details."""
from alembic import op
import sqlalchemy as sa

revision = "v14"
down_revision = "v13"
columns = (("projects", "api_targets"), ("test_cases", "api_config"),
           ("executions", "api_result"))


def upgrade():
    for table, name in columns:
        op.add_column(table, sa.Column(name, sa.JSON(), nullable=True))
    op.create_index("ix_executions_api_rate", "executions", ["executed_by_id", "executed_at"])


def downgrade():
    op.drop_index("ix_executions_api_rate", table_name="executions")
    for table, name in reversed(columns):
        op.drop_column(table, name)
