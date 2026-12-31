"""Requirement change history, stable plan identity and execution revision."""
from alembic import op
import sqlalchemy as sa

revision = "v16"
down_revision = "v15"


def upgrade():
    op.add_column("requirements", sa.Column("revisions", sa.JSON()))
    op.add_column("test_cases", sa.Column("regression_key", sa.String()))
    op.execute("UPDATE test_cases SET regression_key = replace(gen_random_uuid()::text, '-', '')")
    op.alter_column("test_cases", "regression_key", nullable=False)
    op.add_column("executions", sa.Column("requirement_revision", sa.Integer(),
                                         nullable=False, server_default="1"))


def downgrade():
    op.drop_column("executions", "requirement_revision")
    op.drop_column("test_cases", "regression_key")
    op.drop_column("requirements", "revisions")
