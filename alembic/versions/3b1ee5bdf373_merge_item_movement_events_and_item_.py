"""merge item_movement_events and item_corrections"""
from alembic import op
import sqlalchemy as sa

revision = '3b1ee5bdf373'
down_revision = ('b4c9920f1e73', 'c930e6fa21b8')
branch_labels = None
depends_on = None

def upgrade():
    pass

def downgrade():
    pass
