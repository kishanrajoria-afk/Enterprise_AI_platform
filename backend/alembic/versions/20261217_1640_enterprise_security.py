"""Tenant isolation, sessions, MFA, audit events, and webhooks.

Revision ID: 20261217_1640
Revises: 20261217_1030
Create Date: 2026-12-17
"""

import uuid

from alembic import op
import sqlalchemy as sa

revision = "20261217_1640"
down_revision = "20261217_1030"
branch_labels = None
depends_on = None


_TENANT_TABLES = {
    "projects": "owner_id",
    "domain_resources": "owner_id",
    "api_keys": "owner_user_id",
    "executions": "owner_id",
    "model_providers": "owner_id",
    "governed_models": "owner_id",
    "prompt_versions": "owner_id",
    "model_routes": "owner_id",
    "model_invocations": "owner_id",
    "governance_policies": "owner_id",
    "model_evaluation_runs": "owner_id",
    "stored_objects": "owner_id",
}


def _add_column_if_missing(table: str, column: sa.Column) -> None:
    columns = {item["name"] for item in sa.inspect(op.get_bind()).get_columns(table)}
    if column.name not in columns:
        op.add_column(table, column)


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "tenants" not in tables:
        op.create_table(
            "tenants",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("external_id", sa.String(), unique=True, nullable=True),
            sa.Column("created_by", sa.String(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    if "tenant_memberships" not in tables:
        op.create_table(
            "tenant_memberships",
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("role", sa.String(), nullable=False),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    _add_column_if_missing(
        "users",
        sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    _add_column_if_missing("users", sa.Column("mfa_secret_ciphertext", sa.Text(), nullable=True))
    _add_column_if_missing(
        "users",
        sa.Column("mfa_recovery_hashes", sa.Text(), nullable=False, server_default="[]"),
    )

    tenant_by_user = {}
    connection = op.get_bind()
    users = connection.execute(sa.text("SELECT id, email FROM users")).mappings().all()
    existing_memberships = connection.execute(
        sa.text("SELECT tenant_id, user_id FROM tenant_memberships")
    ).mappings().all()
    for membership in existing_memberships:
        tenant_by_user[membership["user_id"]] = membership["tenant_id"]
    for user in users:
        if user["id"] in tenant_by_user:
            continue
        tenant_id = f"tenant_{uuid.uuid4().hex[:16]}"
        connection.execute(
            sa.text(
                "INSERT INTO tenants (id, name, created_by) "
                "VALUES (:id, :name, :created_by)"
            ),
            {
                "id": tenant_id,
                "name": f"{user['email']} workspace",
                "created_by": user["id"],
            },
        )
        connection.execute(
            sa.text(
                "INSERT INTO tenant_memberships (tenant_id, user_id, role) "
                "VALUES (:tenant_id, :user_id, 'owner')"
            ),
            {"tenant_id": tenant_id, "user_id": user["id"]},
        )
        tenant_by_user[user["id"]] = tenant_id

    for table, owner_column in _TENANT_TABLES.items():
        if table not in set(sa.inspect(op.get_bind()).get_table_names()):
            continue
        _add_column_if_missing(table, sa.Column("tenant_id", sa.String(), nullable=True))
        connection = op.get_bind()
        for user_id, tenant_id in tenant_by_user.items():
            connection.execute(
                sa.text(
                    f"UPDATE {table} SET tenant_id = :tenant_id "
                    f"WHERE {owner_column} = :user_id AND tenant_id IS NULL"
                ),
                {"tenant_id": tenant_id, "user_id": user_id},
            )

    if "governance_policies" in set(sa.inspect(op.get_bind()).get_table_names()):
        op.create_table(
            "governance_policies_tenant_new",
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id"), primary_key=True),
            sa.Column("policy_json", sa.Text(), nullable=False),
            sa.Column("updated_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.execute(
            """INSERT INTO governance_policies_tenant_new
            (owner_id, tenant_id, policy_json, updated_at)
            SELECT owner_id, tenant_id, policy_json, updated_at FROM governance_policies
            WHERE tenant_id IS NOT NULL"""
        )
        op.drop_table("governance_policies")
        op.rename_table("governance_policies_tenant_new", "governance_policies")

    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "user_sessions" not in tables:
        op.create_table(
            "user_sessions",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(), nullable=False),
            sa.Column("expires_at", sa.String(), nullable=False),
            sa.Column("last_used_at", sa.String(), nullable=False),
            sa.Column("revoked_at", sa.String(), nullable=True),
            sa.Column("user_agent", sa.String(), nullable=True),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_user_sessions_user", "user_sessions", ["user_id", "revoked_at"])
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "login_challenges" not in tables:
        op.create_table(
            "login_challenges",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("challenge_hash", sa.String(), unique=True, nullable=False),
            sa.Column("code_hash", sa.String(), nullable=False),
            sa.Column("purpose", sa.String(), nullable=False),
            sa.Column("expires_at", sa.String(), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("consumed_at", sa.String(), nullable=True),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "external_identities" not in tables:
        op.create_table(
            "external_identities",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("issuer", sa.String(), nullable=False),
            sa.Column("subject", sa.String(), nullable=False),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("issuer", "subject", name="uq_external_identity_issuer_subject"),
        )
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "security_audit_events" not in tables:
        op.create_table(
            "security_audit_events",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id"), nullable=True),
            sa.Column("actor_id", sa.String(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("request_id", sa.String(), nullable=True),
            sa.Column("action", sa.String(), nullable=False),
            sa.Column("target_type", sa.String(), nullable=False),
            sa.Column("method", sa.String(), nullable=True),
            sa.Column("path", sa.String(), nullable=True),
            sa.Column("status_code", sa.Integer(), nullable=True),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index(
            "ix_security_audit_tenant_created",
            "security_audit_events",
            ["tenant_id", "created_at"],
        )
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "webhook_endpoints" not in tables:
        op.create_table(
            "webhook_endpoints",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("url", sa.String(), nullable=False),
            sa.Column("secret_ciphertext", sa.Text(), nullable=False),
            sa.Column("event_types_json", sa.Text(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_webhook_tenant_active", "webhook_endpoints", ["tenant_id", "is_active"])


def downgrade() -> None:
    if "governance_policies" in sa.inspect(op.get_bind()).get_table_names():
        op.create_table(
            "governance_policies_legacy",
            sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("policy_json", sa.Text(), nullable=False),
            sa.Column("updated_at", sa.String(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        rows = op.get_bind().execute(
            sa.text(
                """SELECT owner_id, policy_json, updated_at FROM governance_policies
                ORDER BY updated_at DESC"""
            )
        ).mappings()
        seen_owners = set()
        for row in rows:
            if row["owner_id"] in seen_owners:
                continue
            op.get_bind().execute(
                sa.text(
                    """INSERT INTO governance_policies_legacy
                    (owner_id, policy_json, updated_at)
                    VALUES (:owner_id, :policy_json, :updated_at)"""
                ),
                dict(row),
            )
            seen_owners.add(row["owner_id"])
        op.drop_table("governance_policies")
        op.rename_table("governance_policies_legacy", "governance_policies")

    for table in (
        "webhook_endpoints",
        "security_audit_events",
        "external_identities",
        "login_challenges",
        "user_sessions",
    ):
        op.drop_table(table)
    for table in reversed(tuple(_TENANT_TABLES)):
        table_columns = {
            column["name"]
            for column in sa.inspect(op.get_bind()).get_columns(table)
        } if table in sa.inspect(op.get_bind()).get_table_names() else set()
        if "tenant_id" in table_columns:
            op.drop_column(table, "tenant_id")
    for column in ("mfa_recovery_hashes", "mfa_secret_ciphertext", "mfa_enabled"):
        op.drop_column("users", column)
    op.drop_table("tenant_memberships")
    op.drop_table("tenants")
