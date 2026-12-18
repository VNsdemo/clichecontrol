from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Integer, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    actor_username: Mapped[str] = mapped_column(String(80), default="system")
    action: Mapped[str] = mapped_column(String(80), index=True)
    entity_type: Mapped[str] = mapped_column(String(60), index=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

class SequenceCounter(Base):
    __tablename__ = "sequence_counters"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    next_value: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

class ImportBatch(Base):
    """Registro de cada carga de origem. Nunca apaga snapshots anteriores."""
    __tablename__ = "import_batches"
    id: Mapped[int] = mapped_column(primary_key=True)
    source_kind: Mapped[str] = mapped_column(String(30), index=True)  # dbftp | cliches
    filename: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    imported_count: Mapped[int] = mapped_column(Integer, default=0)
    conflict_count: Mapped[int] = mapped_column(Integer, default=0)
    summary_json: Mapped[str] = mapped_column(Text, default="{}")
    source_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    imported_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

class SourceRecord(Base):
    """Snapshot integral de uma linha de XLSX, inclusive duplicatas e referências ambíguas."""
    __tablename__ = "source_records"
    __table_args__ = (
        UniqueConstraint("import_batch_id", "source_sheet", "source_row_number", name="uq_source_record_location"),
        Index("ix_source_record_key", "source_sheet", "record_key"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"), index=True)
    source_sheet: Mapped[str] = mapped_column(String(80), index=True)
    source_row_number: Mapped[int] = mapped_column(Integer)
    record_key: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    row_hash: Mapped[str] = mapped_column(String(64), index=True)
    raw_json: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="preserved", index=True)  # applied | conflict | preserved | ignored
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), nullable=True, index=True)

class TechnicalReference(Base):
    """Posição técnica DBFTP fiel à origem; a referência pode não ser uma placa física."""
    __tablename__ = "technical_references"
    __table_args__ = (UniqueConstraint("source_record_id", "position", name="uq_technical_reference_source_position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    source_record_id: Mapped[int] = mapped_column(ForeignKey("source_records.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), nullable=True, index=True)
    position: Mapped[int] = mapped_column(Integer)
    color: Mapped[str | None] = mapped_column(String(160), nullable=True)
    pantone: Mapped[str | None] = mapped_column(String(160), nullable=True)
    reference_raw: Mapped[str | None] = mapped_column(String(200), nullable=True)
    diameter: Mapped[str | None] = mapped_column(String(80), nullable=True)
    angle: Mapped[str | None] = mapped_column(String(80), nullable=True)
    lineature: Mapped[str | None] = mapped_column(String(80), nullable=True)
    classification: Mapped[str] = mapped_column(String(30), default="unknown", index=True)
    plate_id: Mapped[int | None] = mapped_column(ForeignKey("plates.id"), nullable=True, index=True)

class ImportIssue(Base):
    """Divergência de origem que exige análise; nunca é resolvida por heurística silenciosa."""
    __tablename__ = "import_issues"
    id: Mapped[int] = mapped_column(primary_key=True)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"), index=True)
    source_record_id: Mapped[int | None] = mapped_column(ForeignKey("source_records.id", ondelete="SET NULL"), nullable=True, index=True)
    issue_type: Mapped[str] = mapped_column(String(60), index=True)
    severity: Mapped[str] = mapped_column(String(16), default="warning", index=True)
    message: Mapped[str] = mapped_column(Text)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    resolved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
