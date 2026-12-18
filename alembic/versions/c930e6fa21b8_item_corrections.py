"""preserve audited manual corrections to DBFTP item fields"""
from alembic import op
import sqlalchemy as sa

revision = "c930e6fa21b8"
down_revision = "a81f4d0c92b6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "item_corrections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("field_name", sa.String(length=40), nullable=False),
        sa.Column("source_value", sa.Text(), nullable=True),
        sa.Column("override_value", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("updated_by_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("item_id", "field_name", name="uq_item_correction_field"),
    )
    op.create_index("ix_item_corrections_item_id", "item_corrections", ["item_id"], unique=False)


def downgrade():
    op.drop_index("ix_item_corrections_item_id", table_name="item_corrections")
    op.drop_table("item_corrections")
