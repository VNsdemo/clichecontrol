"""add append-only item state movement history"""
from alembic import op
import sqlalchemy as sa

revision = "b4c9920f1e73"
down_revision = "a81f4d0c92b6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "item_movement_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("item_code_snapshot", sa.String(length=40), nullable=False),
        sa.Column("previous_state", sa.String(length=24), nullable=True),
        sa.Column("new_state", sa.String(length=24), nullable=False),
        sa.Column("folder_id", sa.Integer(), nullable=True),
        sa.Column("folder_address_snapshot", sa.String(length=120), nullable=True),
        sa.Column("location_snapshot", sa.String(length=160), nullable=True),
        sa.Column("op_number", sa.String(length=40), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "new_state IN ('received', 'stored', 'glued', 'in_machine', 'unglued', 'other')",
            name="ck_item_movement_events_valid_new_state",
        ),
        sa.CheckConstraint(
            "previous_state IS NULL OR previous_state IN ('received', 'stored', 'glued', 'in_machine', 'unglued', 'other')",
            name="ck_item_movement_events_valid_previous_state",
        ),
        sa.ForeignKeyConstraint(["folder_id"], ["folders.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_item_movement_events_item_id", "item_movement_events", ["item_id"], unique=False)
    op.create_index("ix_item_movement_events_folder_id", "item_movement_events", ["folder_id"], unique=False)
    op.create_index("ix_item_movement_events_user_id", "item_movement_events", ["user_id"], unique=False)
    op.create_index("ix_item_movement_events_created_at", "item_movement_events", ["created_at"], unique=False)
    op.create_index("ix_item_movement_item_created", "item_movement_events", ["item_id", "created_at"], unique=False)


def downgrade():
    op.drop_index("ix_item_movement_item_created", table_name="item_movement_events")
    op.drop_index("ix_item_movement_events_created_at", table_name="item_movement_events")
    op.drop_index("ix_item_movement_events_user_id", table_name="item_movement_events")
    op.drop_index("ix_item_movement_events_folder_id", table_name="item_movement_events")
    op.drop_index("ix_item_movement_events_item_id", table_name="item_movement_events")
    op.drop_table("item_movement_events")
