"""source preservation, import issues, physical verification and current references"""
from alembic import op
import sqlalchemy as sa

revision = "9b31f15d7a42"
down_revision = "fb676553a571"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("items", sa.Column("source_conflict", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("items", sa.Column("source_review_note", sa.Text(), nullable=True))
    op.create_index("ix_items_source_conflict", "items", ["source_conflict"], unique=False)
    op.add_column("items", sa.Column("supplier", sa.String(length=200), nullable=True))
    op.add_column("items", sa.Column("gar", sa.String(length=80), nullable=True))
    op.add_column("items", sa.Column("print_code", sa.String(length=80), nullable=True))
    op.add_column("items", sa.Column("source_status", sa.String(length=40), nullable=True))
    op.add_column("items", sa.Column("source_situation", sa.String(length=40), nullable=True))
    for col in ("gar", "print_code", "source_status", "source_situation"):
        op.create_index(f"ix_items_{col}", "items", [col], unique=False)
    op.create_index("uq_folder_item_single_folder_per_code", "folder_items", ["item_id"], unique=True)

    op.add_column("folders", sa.Column("physical_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_folders_physical_verified", "folders", ["physical_verified"], unique=False)

    op.add_column("plates", sa.Column("physical_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_plates_physical_verified", "plates", ["physical_verified"], unique=False)
    # Legacy rows that were manually created as available keep their status.

    op.add_column("plate_item_links", sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_index("ix_plate_item_links_is_current", "plate_item_links", ["is_current"], unique=False)

    op.create_table(
        "import_batches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_kind", sa.String(length=30), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("imported_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("conflict_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("summary_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("source_path", sa.String(length=500), nullable=True),
        sa.Column("imported_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["imported_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_import_batches_source_kind", "import_batches", ["source_kind"], unique=False)
    op.create_index("ix_import_batches_sha256", "import_batches", ["sha256"], unique=False)
    op.create_index("ix_import_batches_created_at", "import_batches", ["created_at"], unique=False)

    op.create_table(
        "source_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("import_batch_id", sa.Integer(), nullable=False),
        sa.Column("source_sheet", sa.String(length=80), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("record_key", sa.String(length=160), nullable=True),
        sa.Column("row_hash", sa.String(length=64), nullable=False),
        sa.Column("raw_json", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="preserved"),
        sa.Column("item_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["import_batch_id"], ["import_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("import_batch_id", "source_sheet", "source_row_number", name="uq_source_record_location"),
    )
    op.create_index("ix_source_records_import_batch_id", "source_records", ["import_batch_id"], unique=False)
    op.create_index("ix_source_records_source_sheet", "source_records", ["source_sheet"], unique=False)
    op.create_index("ix_source_records_record_key", "source_records", ["record_key"], unique=False)
    op.create_index("ix_source_records_row_hash", "source_records", ["row_hash"], unique=False)
    op.create_index("ix_source_records_status", "source_records", ["status"], unique=False)
    op.create_index("ix_source_records_item_id", "source_records", ["item_id"], unique=False)
    op.create_index("ix_source_record_key", "source_records", ["source_sheet", "record_key"], unique=False)

    op.create_table(
        "technical_references",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_record_id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("color", sa.String(length=160), nullable=True),
        sa.Column("pantone", sa.String(length=160), nullable=True),
        sa.Column("reference_raw", sa.String(length=200), nullable=True),
        sa.Column("diameter", sa.String(length=80), nullable=True),
        sa.Column("angle", sa.String(length=80), nullable=True),
        sa.Column("lineature", sa.String(length=80), nullable=True),
        sa.Column("classification", sa.String(length=30), nullable=False, server_default="unknown"),
        sa.Column("plate_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["source_record_id"], ["source_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"]),
        sa.ForeignKeyConstraint(["plate_id"], ["plates.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_record_id", "position", name="uq_technical_reference_source_position"),
    )
    for col in ("source_record_id", "item_id", "classification", "plate_id"):
        op.create_index(f"ix_technical_references_{col}", "technical_references", [col], unique=False)

    op.create_table(
        "import_issues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("import_batch_id", sa.Integer(), nullable=False),
        sa.Column("source_record_id", sa.Integer(), nullable=True),
        sa.Column("issue_type", sa.String(length=60), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="warning"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["import_batch_id"], ["import_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_record_id"], ["source_records.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["resolved_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ("import_batch_id", "source_record_id", "issue_type", "severity", "resolved_at", "created_at"):
        op.create_index(f"ix_import_issues_{col}", "import_issues", [col], unique=False)


def downgrade():
    for col in ("import_batch_id", "source_record_id", "issue_type", "severity", "resolved_at", "created_at"):
        op.drop_index(f"ix_import_issues_{col}", table_name="import_issues")
    op.drop_table("import_issues")
    for col in ("source_record_id", "item_id", "classification", "plate_id"):
        op.drop_index(f"ix_technical_references_{col}", table_name="technical_references")
    op.drop_table("technical_references")
    op.drop_index("ix_source_record_key", table_name="source_records")
    for col in ("import_batch_id", "source_sheet", "record_key", "row_hash", "status", "item_id"):
        op.drop_index(f"ix_source_records_{col}", table_name="source_records")
    op.drop_table("source_records")
    for col in ("source_kind", "sha256", "created_at"):
        op.drop_index(f"ix_import_batches_{col}", table_name="import_batches")
    op.drop_table("import_batches")
    op.drop_index("ix_plate_item_links_is_current", table_name="plate_item_links")
    op.drop_column("plate_item_links", "is_current")
    op.drop_index("ix_plates_physical_verified", table_name="plates")
    op.drop_column("plates", "physical_verified")
    op.drop_index("ix_folders_physical_verified", table_name="folders")
    op.drop_column("folders", "physical_verified")
    op.drop_index("uq_folder_item_single_folder_per_code", table_name="folder_items")
    for col in ("gar", "print_code", "source_status", "source_situation"):
        op.drop_index(f"ix_items_{col}", table_name="items")
    op.drop_column("items", "source_situation")
    op.drop_column("items", "source_status")
    op.drop_column("items", "print_code")
    op.drop_column("items", "gar")
    op.drop_column("items", "supplier")
    op.drop_index("ix_items_source_conflict", table_name="items")
    op.drop_column("items", "source_review_note")
    op.drop_column("items", "source_conflict")
