import re

from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal

from app.models.preferences import (
    DEFAULT_ACCENT_COLOR,
    DEFAULT_ANIMATION_INTENSITY,
    DEFAULT_BACKGROUND_EFFECTS,
    DEFAULT_DENSITY,
    DEFAULT_GLASS_EFFECTS,
    DEFAULT_GRADIENTS,
    DEFAULT_MOTION_FLAIR,
    DEFAULT_PRIMARY_COLOR,
    DEFAULT_THEME,
    DEFAULT_VISUAL_INTENSITY,
    LEGACY_THEME_ALIASES,
)

_THEME_KEYS = Literal[
    "industrial-command",
    "liquid-glass",
    "precision-light",
    "midnight-control",
    "graphite-executive",
    "blueprint-studio",
    "aurora-glass",
    "obsidian-motion",
    "porcelain-light",
]
_ANIMATION_KEYS = Literal["off", "subtle", "normal"]
_DENSITY_KEYS = Literal["compact", "normal", "relaxed"]
_INTENSITY_KEYS = Literal["muted", "standard", "vivid"]
_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def _require_nonempty(value: str | None, label: str) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} não pode ficar em branco.")
    return stripped


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)

class FolderCreate(BaseModel):
    sequence_number: int | None = Field(default=None, ge=1)
    cabinet: str = Field(min_length=1, max_length=20)
    drawer: str = Field(min_length=1, max_length=20)
    item_codes: list[str] = Field(min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("cabinet", "drawer")
    @classmethod
    def validate_location_fields(cls, value: str) -> str:
        return _require_nonempty(value, "Armário/gaveta") or ""

class FolderPatch(BaseModel):
    cabinet: str | None = Field(default=None, max_length=20)
    drawer: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=1000)
    active: bool | None = None

    @field_validator("cabinet", "drawer")
    @classmethod
    def validate_patch_fields(cls, value: str | None) -> str | None:
        return _require_nonempty(value, "Armário/gaveta")

class ItemCorrectionPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, max_length=5000)
    cut_code: str | None = Field(default=None, max_length=40)
    client: str | None = Field(default=None, max_length=200)
    supplier: str | None = Field(default=None, max_length=200)
    gar: str | None = Field(default=None, max_length=80)
    print_code: str | None = Field(default=None, max_length=80)
    previous_code: str | None = Field(default=None, max_length=80)
    project_code: str | None = Field(default=None, max_length=80)
    item_type: str | None = Field(default=None, max_length=80)
    source_status: str | None = Field(default=None, max_length=40)
    source_situation: str | None = Field(default=None, max_length=40)
    machine_location: str | None = Field(default=None, max_length=80)
    clear_fields: list[str] = Field(default_factory=list, max_length=12)
    reason: str = Field(min_length=5, max_length=500)

    @field_validator(
        "description", "cut_code", "client", "supplier", "gar", "print_code",
        "previous_code", "project_code", "item_type", "source_status", "source_situation", "machine_location",
    )
    @classmethod
    def normalize_optional_item_fields(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("clear_fields")
    @classmethod
    def validate_clear_fields(cls, values: list[str]) -> list[str]:
        allowed = {
            "description", "cut_code", "client", "supplier", "gar", "print_code",
            "previous_code", "project_code", "item_type", "source_status", "source_situation", "machine_location",
        }
        if len(values) != len(set(values)) or any(value not in allowed for value in values):
            raise ValueError("A lista de reversão contém campo inválido ou repetido.")
        return values

    @field_validator("reason")
    @classmethod
    def validate_item_correction_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Justificativa deve ter pelo menos 5 caracteres.")
        return cleaned

class PlatePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    color: str | None = Field(default=None, max_length=120)
    pantone: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("color", "pantone", "description")
    @classmethod
    def normalize_optional_plate_fields(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("reason")
    @classmethod
    def validate_plate_edit_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Justificativa deve ter pelo menos 5 caracteres.")
        return cleaned

class LinkPlateIn(BaseModel):
    folder_id: int
    plate_code: str = Field(min_length=1, max_length=100)
    color: str = Field(min_length=1, max_length=120)
    pantone: str | None = Field(default=None, max_length=120)
    item_codes: list[str] = Field(min_length=1, max_length=100)
    position: int = Field(default=0, ge=0, le=1000)
    side: Literal["front", "reverse", "unknown"] = "unknown"
    external_partner: Literal["ETHOS", "KROMIALABEL"] | None = None

    @field_validator("plate_code", "color")
    @classmethod
    def validate_plate_fields(cls, value: str) -> str:
        return _require_nonempty(value, "Identificação/cor") or ""

class MovementIn(BaseModel):
    folder_id: int
    action: Literal["withdrawal", "return"]
    op_number: str | None = Field(default=None, max_length=40)
    selection_mode: Literal["all", "selected"] = "all"
    plate_ids: list[int] = Field(default_factory=list, max_length=300)
    notes: str | None = Field(default=None, max_length=1000)
    idempotency_key: str | None = Field(default=None, max_length=64)

    @field_validator("op_number")
    @classmethod
    def normalize_op_number(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

class ItemMovementIn(BaseModel):
    new_state: Literal["received", "stored", "glued", "in_machine", "unglued", "other"]
    folder_id: int | None = Field(default=None, ge=1)
    op_number: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("op_number", "notes")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

class DamageIn(BaseModel):
    description: str = Field(min_length=5, max_length=1000)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        cleaned = _require_nonempty(value, "Descrição do dano") or ""
        if len(cleaned) < 5:
            raise ValueError("Descrição do dano deve ter pelo menos 5 caracteres.")
        return cleaned

class ReplacePlateIn(BaseModel):
    new_plate_code: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=12, max_length=200)
    role: Literal["admin", "operator"] = "operator"

    @field_validator("username", "full_name")
    @classmethod
    def validate_user_strings(cls, value: str) -> str:
        return _require_nonempty(value, "Usuário/nome") or ""

class UserUpdate(BaseModel):
    active: bool | None = None
    role: Literal["admin", "operator"] | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=160)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        cleaned = _require_nonempty(value, "Nome completo")
        if cleaned is not None and len(cleaned) < 2:
            raise ValueError("Nome completo deve ter pelo menos 2 caracteres.")
        return cleaned


class PreferencesIn(BaseModel):
    """Preferências visuais do próprio usuário autenticado.

    `extra="forbid"` rejeita campos desconhecidos — inclusive qualquer
    tentativa de informar `user_id` para alterar preferências de terceiros.
    Nenhum CSS arbitrário é aceito: apenas chaves enumeradas e uma cor
    hexadecimal validada.
    """

    model_config = ConfigDict(extra="forbid")

    theme: _THEME_KEYS = DEFAULT_THEME  # type: ignore[assignment]
    animation_intensity: _ANIMATION_KEYS = DEFAULT_ANIMATION_INTENSITY  # type: ignore[assignment]
    glass_effects: bool = DEFAULT_GLASS_EFFECTS
    accent_color: str = Field(default=DEFAULT_ACCENT_COLOR, min_length=7, max_length=7)
    primary_color: str = Field(default=DEFAULT_PRIMARY_COLOR, min_length=7, max_length=7)
    density: _DENSITY_KEYS = DEFAULT_DENSITY  # type: ignore[assignment]
    visual_intensity: _INTENSITY_KEYS = DEFAULT_VISUAL_INTENSITY  # type: ignore[assignment]
    gradients: bool = DEFAULT_GRADIENTS
    motion_flair: bool = DEFAULT_MOTION_FLAIR
    background_effects: bool = DEFAULT_BACKGROUND_EFFECTS

    @field_validator("accent_color", "primary_color")
    @classmethod
    def validate_palette_colors(cls, value: str) -> str:
        if not _COLOR_PATTERN.fullmatch(value):
            raise ValueError("Cores devem ser hexadecimais no formato #RRGGBB.")
        return value.lower()

    @field_validator("theme", "animation_intensity", "density", "visual_intensity")
    @classmethod
    def validate_preference_keys(cls, value: str) -> str:
        cleaned = str(value).strip().lower()
        return LEGACY_THEME_ALIASES.get(cleaned, cleaned)


class PreferencesOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    theme: _THEME_KEYS  # type: ignore[assignment]
    animation_intensity: _ANIMATION_KEYS  # type: ignore[assignment]
    glass_effects: bool
    accent_color: str
    primary_color: str
    density: _DENSITY_KEYS  # type: ignore[assignment]
    visual_intensity: _INTENSITY_KEYS  # type: ignore[assignment]
    gradients: bool
    motion_flair: bool
    background_effects: bool
    updated_at: str | None = None


class SequenceAdjustIn(BaseModel):

    """Ajuste manual do contador de sequência (apenas ADM)."""
    next_value: int = Field(ge=1, description="Próximo valor da sequência")
    reason: str = Field(min_length=5, max_length=500, description="Justificativa para o ajuste")

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Justificativa deve ter pelo menos 5 caracteres.")
        return cleaned
