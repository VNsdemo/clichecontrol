"""retain production order number on movement batches"""
from alembic import op
import sqlalchemy as sa

revision = "a81f4d0c92b6"
down_revision = "4d3c1a2e5f70"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("movement_batches", sa.Column("op_number", sa.String(length=40), nullable=True))


def downgrade():
    op.drop_column("movement_batches", "op_number")
