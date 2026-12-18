"""retain additional DBFTP identity fields for searchable catalog"""
from alembic import op
import sqlalchemy as sa

revision = "4d3c1a2e5f70"
down_revision = "9b31f15d7a42"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("items", sa.Column("previous_code", sa.String(length=80), nullable=True))
    op.add_column("items", sa.Column("project_code", sa.String(length=80), nullable=True))
    op.add_column("items", sa.Column("item_type", sa.String(length=80), nullable=True))
    op.create_index("ix_items_previous_code", "items", ["previous_code"], unique=False)
    op.create_index("ix_items_project_code", "items", ["project_code"], unique=False)
    op.create_index("ix_items_item_type", "items", ["item_type"], unique=False)


def downgrade():
    op.drop_index("ix_items_item_type", table_name="items")
    op.drop_index("ix_items_project_code", table_name="items")
    op.drop_index("ix_items_previous_code", table_name="items")
    op.drop_column("items", "item_type")
    op.drop_column("items", "project_code")
    op.drop_column("items", "previous_code")
