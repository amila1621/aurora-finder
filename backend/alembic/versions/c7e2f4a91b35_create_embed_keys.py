"""create embed_keys

Revision ID: c7e2f4a91b35
Revises: b9c41a82d0a3
Create Date: 2026-09-19 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'c7e2f4a91b35'
down_revision: Union[str, None] = 'b9c41a82d0a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('embed_keys',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('entitlement_id', sa.BigInteger(), nullable=False),
    sa.Column('key_hash', sa.String(length=64), nullable=False),
    sa.Column('key_prefix', sa.String(length=16), nullable=False),
    sa.Column('label', sa.String(length=120), nullable=True),
    sa.Column('allowed_domains', postgresql.ARRAY(sa.String(length=255)), nullable=False),
    sa.Column('revoked_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['entitlement_id'], ['entitlements.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_embed_keys_key_hash', 'embed_keys', ['key_hash'], unique=True)
    op.create_index('idx_embed_keys_entitlement_id', 'embed_keys', ['entitlement_id'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_embed_keys_entitlement_id', table_name='embed_keys')
    op.drop_index('idx_embed_keys_key_hash', table_name='embed_keys')
    op.drop_table('embed_keys')
