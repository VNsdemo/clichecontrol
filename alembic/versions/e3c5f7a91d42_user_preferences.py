"""user preferences table (visual personalization)

Revision ID: e3c5f7a91d42
Revises: 3b1ee5bdf373
Create Date: 2026-12-16

Aditiva: cria apenas a tabela `user_preferences`, com uma linha por usuário,
chave primária em `user_id` e chave estrangeira para `users.id`. Compatível com
SQLite (local/testes) e PostgreSQL (produção).
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "e3c5f7a91d42"
down_revision = "3b1ee5bdf373"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("theme", sa.String(length=40), nullable=False, server_default="industrial-dark"),
        sa.Column("animation_intensity", sa.String(length=20), nullable=False, server_default="normal"),
        sa.Column("glass_effects", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("accent_color", sa.String(length=9), nullable=False, server_default="#f59e0b"),
        sa.Column("density", sa.String(length=20), nullable=False, server_default="normal"),
        sa.Column("background_effects", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_preferences_user_id_users")),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_user_preferences")),
    )


def downgrade() -> None:
    op.drop_table("user_preferences")
