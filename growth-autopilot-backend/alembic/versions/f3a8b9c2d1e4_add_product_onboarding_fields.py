"""add product onboarding fields

Revision ID: f3a8b9c2d1e4
Revises: 81ca0909583c
Create Date: 2026-05-05 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f3a8b9c2d1e4"
down_revision: Union[str, None] = "81ca0909583c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("products", sa.Column("product_url", sa.String(length=1000), nullable=True))
    op.add_column("products", sa.Column("product_description", sa.String(length=2000), nullable=True))
    op.add_column("products", sa.Column("onboarding_context", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    op.add_column("products", sa.Column("playbook_recommendation", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    op.alter_column("products", "onboarding_context", server_default=None)
    op.alter_column("products", "playbook_recommendation", server_default=None)


def downgrade() -> None:
    op.drop_column("products", "playbook_recommendation")
    op.drop_column("products", "onboarding_context")
    op.drop_column("products", "product_description")
    op.drop_column("products", "product_url")
