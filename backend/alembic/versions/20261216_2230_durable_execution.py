"""durable workflow and agent execution records

Revision ID: 20261216_2230
Revises: 20261216_2200
Create Date: 2026-12-16
"""

from alembic import op
import sqlalchemy as sa

revision = "20261216_2230"
down_revision = "20261216_2200"
branch_labels = None
depends_on = None


def upgrade() -> None:
    from sqlalchemy import inspect

    if "executions" in inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "workflow_versions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("workflow_id", sa.String(), sa.ForeignKey("domain_resources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("config_json", sa.Text(), nullable=False),
        sa.Column("created_by", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("workflow_id", "version", name="uq_workflow_versions_workflow_id"),
    )
    op.create_table(
        "agent_runtime_configs",
        sa.Column("agent_id", sa.String(), sa.ForeignKey("domain_resources.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("config_json", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "executions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("resource_kind", sa.String(), nullable=False),
        sa.Column("resource_id", sa.String(), sa.ForeignKey("domain_resources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("definition_version", sa.String(), nullable=True),
        sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("input_json", sa.Text(), nullable=False),
        sa.Column("output_json", sa.Text(), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("retry_delay_seconds", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("scheduled_at", sa.String(), nullable=True),
        sa.Column("next_attempt_at", sa.String(), nullable=False),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("idempotency_key", sa.String(), nullable=True),
        sa.Column("trace_id", sa.String(), nullable=False),
        sa.Column("worker_id", sa.String(), nullable=True),
        sa.Column("lease_until", sa.String(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("started_at", sa.String(), nullable=True),
        sa.Column("completed_at", sa.String(), nullable=True),
        sa.Column("updated_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("owner_id", "idempotency_key", name="uq_execution_owner_idempotency"),
    )
    op.create_index("ix_executions_due", "executions", ["status", "next_attempt_at"])
    op.create_index("ix_executions_resource", "executions", ["resource_kind", "resource_id", "created_at"])
    op.create_table(
        "execution_steps",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("execution_id", sa.String(), sa.ForeignKey("executions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("step_index", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("tool", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("input_json", sa.Text(), nullable=False),
        sa.Column("output_json", sa.Text(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("trace_id", sa.String(), nullable=False),
        sa.Column("started_at", sa.String(), nullable=True),
        sa.Column("completed_at", sa.String(), nullable=True),
        sa.UniqueConstraint("execution_id", "attempt", "step_index", name="uq_execution_steps_attempt_index"),
    )
    op.create_table(
        "execution_events",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("execution_id", sa.String(), sa.ForeignKey("executions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_id", sa.String(), sa.ForeignKey("execution_steps.id", ondelete="CASCADE"), nullable=True),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("data_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("trace_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "execution_artifacts",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("execution_id", sa.String(), sa.ForeignKey("executions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_id", sa.String(), sa.ForeignKey("execution_steps.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("media_type", sa.String(), nullable=False),
        sa.Column("content_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "agent_memory",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("agent_id", sa.String(), sa.ForeignKey("domain_resources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("execution_id", sa.String(), sa.ForeignKey("executions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )


def downgrade() -> None:
    op.drop_table("agent_memory")
    op.drop_table("execution_artifacts")
    op.drop_table("execution_events")
    op.drop_table("execution_steps")
    op.drop_index("ix_executions_resource", table_name="executions")
    op.drop_index("ix_executions_due", table_name="executions")
    op.drop_table("executions")
    op.drop_table("agent_runtime_configs")
    op.drop_table("workflow_versions")
