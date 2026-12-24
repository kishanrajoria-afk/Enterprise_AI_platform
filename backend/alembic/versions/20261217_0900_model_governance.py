"""AI and model governance records

Revision ID: 20261217_0900
Revises: 20261216_2230
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "20261217_0900"
down_revision = "20261216_2230"
branch_labels = None
depends_on = None


def upgrade() -> None:
    from sqlalchemy import inspect

    existing = set(inspect(op.get_bind()).get_table_names())
    if "model_providers" not in existing:
        op.create_table(
            "model_providers",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("adapter", sa.String(), nullable=False),
            sa.Column("base_url", sa.String(), nullable=False),
            sa.Column("credential_ciphertext", sa.Text(), nullable=True),
            sa.Column("credential_hint", sa.String(), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("owner_id", "name", name="uq_model_provider_owner_name"),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "governed_models" not in existing:
        op.create_table(
            "governed_models",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("provider_id", sa.String(), sa.ForeignKey("model_providers.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("provider_model", sa.String(), nullable=False),
            sa.Column("version", sa.String(), nullable=False),
            sa.Column("input_cost_per_million", sa.Float(), nullable=False, server_default="0"),
            sa.Column("output_cost_per_million", sa.Float(), nullable=False, server_default="0"),
            sa.Column("context_window", sa.Integer(), nullable=False, server_default="8192"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("provider_id", "provider_model", "version", name="uq_governed_model_provider_version"),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "prompt_versions" not in existing:
        op.create_table(
            "prompt_versions",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("version", sa.String(), nullable=False),
            sa.Column("system_prompt", sa.Text(), nullable=False, server_default=""),
            sa.Column("user_template", sa.Text(), nullable=False),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("owner_id", "name", "version", name="uq_prompt_owner_version"),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "model_routes" not in existing:
        op.create_table(
            "model_routes",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("strategy", sa.String(), nullable=False),
            sa.Column("model_ids_json", sa.Text(), nullable=False),
            sa.Column("fallback_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("owner_id", "name", name="uq_model_route_owner_name"),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "model_invocations" not in existing:
        op.create_table(
            "model_invocations",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("route_id", sa.String(), sa.ForeignKey("model_routes.id", ondelete="SET NULL"), nullable=True),
            sa.Column("provider_id", sa.String(), sa.ForeignKey("model_providers.id", ondelete="SET NULL"), nullable=True),
            sa.Column("model_id", sa.String(), sa.ForeignKey("governed_models.id", ondelete="SET NULL"), nullable=True),
            sa.Column("prompt_version_id", sa.String(), sa.ForeignKey("prompt_versions.id", ondelete="SET NULL"), nullable=True),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("cost", sa.Float(), nullable=False, server_default="0"),
            sa.Column("quality_score", sa.Float(), nullable=True),
            sa.Column("guardrail_decisions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("error_code", sa.String(), nullable=True),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "governance_policies" not in existing:
        op.create_table(
            "governance_policies",
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("policy_json", sa.Text(), nullable=False),
            sa.Column("updated_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "model_evaluation_runs" not in existing:
        op.create_table(
            "model_evaluation_runs",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("prompt_version_id", sa.String(), sa.ForeignKey("prompt_versions.id", ondelete="SET NULL"), nullable=True),
            sa.Column("model_id", sa.String(), sa.ForeignKey("governed_models.id", ondelete="SET NULL"), nullable=True),
            sa.Column("route_id", sa.String(), sa.ForeignKey("model_routes.id", ondelete="SET NULL"), nullable=True),
            sa.Column("evaluation_type", sa.String(), nullable=False),
            sa.Column("case_count", sa.Integer(), nullable=False),
            sa.Column("passed_count", sa.Integer(), nullable=False),
            sa.Column("mean_score", sa.Float(), nullable=False),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    existing = set(inspect(op.get_bind()).get_table_names())
    if "model_evaluation_cases" not in existing:
        op.create_table(
            "model_evaluation_cases",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("run_id", sa.String(), sa.ForeignKey("model_evaluation_runs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("case_index", sa.Integer(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("score", sa.Float(), nullable=False),
            sa.Column("result_json", sa.Text(), nullable=False),
        )


def downgrade() -> None:
    for table in (
        "model_evaluation_cases", "model_evaluation_runs", "governance_policies",
        "model_invocations", "model_routes", "prompt_versions", "governed_models",
        "model_providers",
    ):
        op.drop_table(table)
