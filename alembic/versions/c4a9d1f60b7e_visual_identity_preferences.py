"""visual identity preferences (4.5.0)

Revision ID: c4a9d1f60b7e
Revises: e3c5f7a91d42
Create Date: 2026-12-16

Aditiva e reversível:
- adiciona as colunas `primary_color`, `visual_intensity` e `gradients` em
  `user_preferences`, com valores padrão coerentes com o modelo ORM;
- renomeia os valores legados de `theme` para as seis identidades visuais da
  versão 4.5.0 (liquid-glass permanece). O downgrade restaura os valores
  anteriores e remove as colunas novas.

Compatível com SQLite (local/testes) e PostgreSQL (produção).
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "c4a9d1f60b7e"
down_revision = "e3c5f7a91d42"
branch_labels = None
depends_on = None

_THEME_FORWARD = [
    ("industrial-dark", "industrial-command"),
    ("clean-light", "precision-light"),
    ("minimal-dark", "blueprint-studio"),
    ("midnight-blue", "midnight-control"),
    ("graphite-pro", "graphite-executive"),
]
_THEME_BACKWARD = [(new, old) for old, new in reversed(_THEME_FORWARD)]


def _retarget_theme(table, pairs):
    for old, new in pairs:
        op.execute(f"UPDATE {table} SET theme = '{new}' WHERE theme = '{old}'")


def upgrade() -> None:
    op.add_column("user_preferences", sa.Column("primary_color", sa.String(length=9), nullable=False, server_default="#f97316"))
    op.add_column("user_preferences", sa.Column("visual_intensity", sa.String(length=20), nullable=False, server_default="standard"))
    op.add_column("user_preferences", sa.Column("gradients", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.execute("UPDATE user_preferences SET accent_color = '#ffb020'")
    _retarget_theme("user_preferences", _THEME_FORWARD)


def downgrade() -> None:
    _retarget_theme("user_preferences", _THEME_BACKWARD)
    op.execute("UPDATE user_preferences SET accent_color = '#f59e0b'")
    op.drop_column("user_preferences", "gradients")
    op.drop_column("user_preferences", "visual_intensity")
    op.drop_column("user_preferences", "primary_color")
