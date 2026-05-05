"""add channel connections and run metadata

Revision ID: 9c1f2e7a4b11
Revises: f3a8b9c2d1e4
Create Date: 2026-05-05 14:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9c1f2e7a4b11"
down_revision: Union[str, None] = "f3a8b9c2d1e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "channel_connections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=True),
        sa.Column("channel_type", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="not_connected"),
        sa.Column("execution_mode", sa.String(length=20), nullable=False, server_default="api"),
        sa.Column("account_name", sa.String(length=255), nullable=True),
        sa.Column("external_account_id", sa.String(length=255), nullable=True),
        sa.Column("auth_provider", sa.String(length=50), nullable=True),
        sa.Column("scopes_granted", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("warnings", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("details", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("encrypted_credentials", sa.Text(), nullable=True),
        sa.Column("startup_owned", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_validated_at", sa.DateTime(), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_channel_connections_tenant_id"), "channel_connections", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_channel_connections_product_id"), "channel_connections", ["product_id"], unique=False)
    op.create_index(op.f("ix_channel_connections_channel_type"), "channel_connections", ["channel_type"], unique=False)
    op.create_index(op.f("ix_channel_connections_status"), "channel_connections", ["status"], unique=False)

    op.add_column(
        "playbook_runs",
        sa.Column("run_metadata", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
    )
    op.alter_column("playbook_runs", "run_metadata", server_default=None)


def downgrade() -> None:
    op.drop_column("playbook_runs", "run_metadata")

    op.drop_index(op.f("ix_channel_connections_status"), table_name="channel_connections")
    op.drop_index(op.f("ix_channel_connections_channel_type"), table_name="channel_connections")
    op.drop_index(op.f("ix_channel_connections_product_id"), table_name="channel_connections")
    op.drop_index(op.f("ix_channel_connections_tenant_id"), table_name="channel_connections")
    op.drop_table("channel_connections")
