from datetime import datetime, timezone
import re
from sqlalchemy import String, Text, Boolean, DateTime, Integer, ForeignKey, UniqueConstraint, Index, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

def now_utc(): return datetime.now(timezone.utc)

class Item(Base):
    """Código do cadastro técnico importado. Não é criado como ficha dentro do CCN."""
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    cut_code: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    client: Mapped[str | None] = mapped_column(String(200), nullable=True)
    supplier: Mapped[str | None] = mapped_column(String(200), nullable=True)
    gar: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    print_code: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    previous_code: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    project_code: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    item_type: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    source_status: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    source_situation: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    source_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    external_location: Mapped[str | None] = mapped_column(String(40), nullable=True)  # ETHOS | KROMIALABEL
    source_inventory_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    source_conflict: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    source_review_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def side(self):
        # Only the six-digit code + terminal A is the confirmed front/back pair.
        return "verso" if re.fullmatch(r"\d{6}A", self.code.upper()) else ("frente" if re.fullmatch(r"\d{6}", self.code.upper()) else "indefinido")

ITEM_DBFTP_FIELDS = (
    "description", "cut_code", "client", "supplier", "gar", "print_code",
    "previous_code", "project_code", "item_type", "source_status", "source_situation",
)

class ItemCorrection(Base):
    __tablename__ = "item_corrections"
    __table_args__ = (
        UniqueConstraint("item_id", "field_name", name="uq_item_correction_field"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id", ondelete="CASCADE"), index=True)
    field_name: Mapped[str] = mapped_column(String(40))
    source_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    override_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason: Mapped[str] = mapped_column(Text)
    updated_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

class Folder(Base):
    """Pasta física = um único jogo. Vários códigos podem identificar o mesmo jogo."""
    __tablename__ = "folders"
    id: Mapped[int] = mapped_column(primary_key=True)
    sequence_number: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    cabinet: Mapped[str] = mapped_column(String(20))
    drawer: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    physical_verified: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    @property
    def address(self): return f"{self.sequence_number} - {self.cabinet} {self.drawer}" if self.cabinet and self.drawer else f"{self.sequence_number} - Endereço pendente"

class FolderItem(Base):
    __tablename__ = "folder_items"
    __table_args__ = (
        UniqueConstraint("folder_id", "item_id", name="uq_folder_item"),
        Index("uq_folder_item_single_folder_per_code", "item_id", unique=True),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    folder_id: Mapped[int] = mapped_column(ForeignKey("folders.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id", ondelete="CASCADE"), index=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

class Plate(Base):
    __tablename__ = "plates"
    id: Mapped[int] = mapped_column(primary_key=True)
    plate_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    pantone: Mapped[str | None] = mapped_column(String(120), nullable=True)
    folder_id: Mapped[int | None] = mapped_column(ForeignKey("folders.id"), nullable=True, index=True)
    custody: Mapped[str] = mapped_column(String(24), default="unknown", index=True)  # in_folder | with_clicheria | external | unknown | discarded
    external_partner: Mapped[str | None] = mapped_column(String(40), nullable=True)
    availability: Mapped[str] = mapped_column(String(20), default="unverified", index=True)  # unverified | available | damaged | discarded
    physical_verified: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    review_required: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    version_root: Mapped[str] = mapped_column(String(100), index=True)
    predecessor_id: Mapped[int | None] = mapped_column(ForeignKey("plates.id"), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    predecessor = relationship("Plate", remote_side=[id], foreign_keys=[predecessor_id])

class PlateItemLink(Base):
    """Uma placa física pode atender vários códigos; vínculo técnico independente."""
    __tablename__ = "plate_item_links"
    __table_args__ = (UniqueConstraint("plate_id", "item_id", "position", name="uq_plate_item_position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    plate_id: Mapped[int] = mapped_column(ForeignKey("plates.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    side: Mapped[str] = mapped_column(String(16), default="unknown")  # front | reverse
    color_snapshot: Mapped[str] = mapped_column(String(120))
    pantone_snapshot: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

class MovementBatch(Base):
    __tablename__ = "movement_batches"
    __table_args__ = (UniqueConstraint("user_id", "idempotency_key", name="uq_movement_user_idempotency"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    folder_id: Mapped[int] = mapped_column(ForeignKey("folders.id"), index=True)
    action: Mapped[str] = mapped_column(String(20))  # withdrawal | return
    op_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    selection_mode: Mapped[str] = mapped_column(String(20))  # all | selected
    plate_count: Mapped[int] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)

class Movement(Base):
    __tablename__ = "movements"
    __table_args__ = (Index("ix_movement_plate_created", "plate_id", "created_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("movement_batches.id"), index=True)
    plate_id: Mapped[int] = mapped_column(ForeignKey("plates.id"), index=True)
    plate_code_snapshot: Mapped[str] = mapped_column(String(100))
    event_type: Mapped[str] = mapped_column(String(30), default="custody_change")
    from_custody: Mapped[str] = mapped_column(String(24))
    to_custody: Mapped[str] = mapped_column(String(24))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)

class ItemMovementEvent(Base):
    """Append-only operational state change for an item code."""
    __tablename__ = "item_movement_events"
    __table_args__ = (
        CheckConstraint(
            "new_state IN ('received', 'stored', 'glued', 'in_machine', 'unglued', 'other')",
            name="valid_new_state",
        ),
        CheckConstraint(
            "previous_state IS NULL OR previous_state IN ('received', 'stored', 'glued', 'in_machine', 'unglued', 'other')",
            name="valid_previous_state",
        ),
        Index("ix_item_movement_item_created", "item_id", "created_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id", ondelete="RESTRICT"), index=True)
    item_code_snapshot: Mapped[str] = mapped_column(String(40))
    previous_state: Mapped[str | None] = mapped_column(String(24), nullable=True)
    new_state: Mapped[str] = mapped_column(String(24))
    folder_id: Mapped[int | None] = mapped_column(ForeignKey("folders.id", ondelete="SET NULL"), nullable=True, index=True)
    folder_address_snapshot: Mapped[str | None] = mapped_column(String(120), nullable=True)
    location_snapshot: Mapped[str | None] = mapped_column(String(160), nullable=True)
    op_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)

class Defect(Base):
    __tablename__ = "defects"
    id: Mapped[int] = mapped_column(primary_key=True)
    plate_id: Mapped[int] = mapped_column(ForeignKey("plates.id"), index=True)
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True)
    reported_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    resolved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class PlateVersion(Base):
    __tablename__ = "plate_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    old_plate_id: Mapped[int] = mapped_column(ForeignKey("plates.id"), unique=True)
    new_plate_id: Mapped[int] = mapped_column(ForeignKey("plates.id"), unique=True)
    reason: Mapped[str] = mapped_column(String(40), default="reengraving")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
