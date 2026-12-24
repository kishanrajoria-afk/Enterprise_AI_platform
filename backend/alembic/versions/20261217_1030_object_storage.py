"""Add object storage metadata and artifact object keys.

Revision ID: 20261217_1030
Revises: 20261217_0900
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "20261217_1030"
down_revision = "20261217_0900"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "object_key" not in {
        column["name"] for column in inspector.get_columns("execution_artifacts")
    }:
        op.add_column("execution_artifacts", sa.Column("object_key", sa.String(), nullable=True))

    if "stored_objects" not in inspector.get_table_names():
        op.create_table(
            "stored_objects",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True),
            sa.Column("category", sa.String(), nullable=False),
            sa.Column("object_key", sa.String(), nullable=False, unique=True),
            sa.Column("file_name", sa.String(), nullable=False),
            sa.Column("content_type", sa.String(), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False),
            sa.Column("sha256", sa.String(), nullable=False),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    index_names = {
        index["name"] for index in sa.inspect(op.get_bind()).get_indexes("stored_objects")
    }
    if "ix_stored_objects_owner_category" not in index_names:
        op.create_index("ix_stored_objects_owner_category", "stored_objects", ["owner_id", "category"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "stored_objects" in inspector.get_table_names():
        op.drop_index("ix_stored_objects_owner_category", table_name="stored_objects")
        op.drop_table("stored_objects")
    if "object_key" in {
        column["name"] for column in inspector.get_columns("execution_artifacts")
    }:
        op.drop_column("execution_artifacts", "object_key")
