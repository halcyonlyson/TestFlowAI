"""Add Bug comments and assignee metadata."""
from alembic import op
import sqlalchemy as sa

revision = "v20"
down_revision = "v19"


def upgrade():
    op.add_column("bugs", sa.Column("assigned_to_id", sa.Integer(), sa.ForeignKey("users.id")))
    op.add_column("bugs", sa.Column("assigned_by_id", sa.Integer(), sa.ForeignKey("users.id")))
    op.add_column("bugs", sa.Column("assigned_at", sa.String()))
    op.create_index("ix_bugs_assigned_to_id", "bugs", ["assigned_to_id"])
    op.create_index("ix_bugs_assigned_by_id", "bugs", ["assigned_by_id"])
    op.create_table(
        "bug_comments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bug_id", sa.Integer(), sa.ForeignKey("bugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
    )
    op.create_index("ix_bug_comments_bug", "bug_comments", ["bug_id"])
    op.create_index("ix_bug_comments_author_id", "bug_comments", ["author_id"])


def downgrade():
    op.drop_index("ix_bug_comments_author_id", table_name="bug_comments")
    op.drop_index("ix_bug_comments_bug", table_name="bug_comments")
    op.drop_table("bug_comments")
    op.drop_index("ix_bugs_assigned_by_id", table_name="bugs")
    op.drop_index("ix_bugs_assigned_to_id", table_name="bugs")
    op.drop_column("bugs", "assigned_at")
    op.drop_column("bugs", "assigned_by_id")
    op.drop_column("bugs", "assigned_to_id")
