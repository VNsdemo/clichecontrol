from datetime import datetime, timezone
from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

DEFAULT_THEME = "industrial-command"
LEGACY_THEME_ALIASES = {
    "industrial-dark": "industrial-command",
    "liquid-glass": "liquid-glass",
    "clean-light": "precision-light",
    "minimal-dark": "blueprint-studio",
    "midnight-blue": "midnight-control",
    "graphite-pro": "graphite-executive",
}
DEFAULT_ANIMATION_INTENSITY = "normal"
DEFAULT_DENSITY = "normal"
DEFAULT_ACCENT_COLOR = "#ffb020"
DEFAULT_PRIMARY_COLOR = "#f97316"
DEFAULT_VISUAL_INTENSITY = "standard"
DEFAULT_GLASS_EFFECTS = False
DEFAULT_BACKGROUND_EFFECTS = False
DEFAULT_GRADIENTS = False
DEFAULT_MOTION_FLAIR = False


class UserPreference(Base):
    """Personalização visual individual, uma linha por usuário."""

    __tablename__ = "user_preferences"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    theme: Mapped[str] = mapped_column(String(40), default=DEFAULT_THEME, nullable=False)
    animation_intensity: Mapped[str] = mapped_column(String(20), default=DEFAULT_ANIMATION_INTENSITY, nullable=False)
    glass_effects: Mapped[bool] = mapped_column(Boolean, default=DEFAULT_GLASS_EFFECTS, nullable=False)
    accent_color: Mapped[str] = mapped_column(String(9), default=DEFAULT_ACCENT_COLOR, nullable=False)
    primary_color: Mapped[str] = mapped_column(String(9), default=DEFAULT_PRIMARY_COLOR, nullable=False)
    density: Mapped[str] = mapped_column(String(20), default=DEFAULT_DENSITY, nullable=False)
    visual_intensity: Mapped[str] = mapped_column(String(20), default=DEFAULT_VISUAL_INTENSITY, nullable=False)
    gradients: Mapped[bool] = mapped_column(Boolean, default=DEFAULT_GRADIENTS, nullable=False)
    motion_flair: Mapped[bool] = mapped_column(Boolean, default=DEFAULT_MOTION_FLAIR, nullable=False)
    background_effects: Mapped[bool] = mapped_column(Boolean, default=DEFAULT_BACKGROUND_EFFECTS, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
