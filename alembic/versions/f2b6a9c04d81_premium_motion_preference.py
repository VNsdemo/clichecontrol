"""premium motion preference (4.5.0-r2)

Revision ID: f2b6a9c04d81
Revises: c4a9d1f60b7e
Create Date: 2026-12-16

Aditiva e reversível: adiciona apenas a coluna booleana `motion_flair` em
`user_preferences` (animações premium opt-in). Compatível com SQLite e
PostgreSQL; o downgrade remove a coluna sem tocar em dados existentes.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "f2b6a9c04d81"
down_revision = "c4a9d1f60b7e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user_preferences", sa.Column("motion_flair", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("user_preferences", "motion_flair")
