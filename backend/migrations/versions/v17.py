"""Store bug evidence metadata without exposing files publicly."""
from alembic import op
import sqlalchemy as sa

revision = "v17"
down_revision = "v16"


def upgrade():
    op.create_table(
        "bug_evidence",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bug_id", sa.Integer(), sa.ForeignKey("bugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_filename", sa.String(), nullable=False),
        sa.Column("media_type", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False, unique=True),
        sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("uploaded_at", sa.String(), nullable=False),
    )
    op.create_index("ix_bug_evidence_bug", "bug_evidence", ["bug_id"])
    op.create_index("ix_bug_evidence_uploaded_by_id", "bug_evidence", ["uploaded_by_id"])


def downgrade():
    op.drop_index("ix_bug_evidence_uploaded_by_id", table_name="bug_evidence")
    op.drop_index("ix_bug_evidence_bug", table_name="bug_evidence")
    op.drop_table("bug_evidence")
