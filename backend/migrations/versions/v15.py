"""Invalidate duplicate decisions on changes without rewriting history."""
from alembic import op
import sqlalchemy as sa

revision = "v15"
down_revision = "v14"


def upgrade():
    op.add_column("test_cases", sa.Column("content_revision", sa.String()))
    op.execute("UPDATE test_cases SET content_revision = replace(gen_random_uuid()::text, '-', '')")
    op.alter_column("test_cases", "content_revision", nullable=False)
    op.create_index("ix_audit_review", "audit_logs",
                    ["project_id", "resource_type", "resource_id", "action"])


def downgrade():
    op.drop_index("ix_audit_review", table_name="audit_logs")
    op.drop_column("test_cases", "content_revision")
