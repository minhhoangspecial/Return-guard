"""Centralized environment configuration and application constants."""
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

POLICY_TTL_DAYS = 30
MAX_RECEIPTS_PER_USER = 200
MAX_UPLOAD_BYTES = 5_000_000
MAX_CONTENT_LENGTH = 6_500_000
ALLOWED_IMAGE_TYPES = ("image/jpeg", "image/png", "image/webp", "image/gif")
REMINDER_ALARM_DAYS = (7, 3, 1)


def _split_csv(value: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in value.split(",") if item.strip())


def _default_static_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "frontend" / "dist"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    gemini_fallback_models: tuple[str, ...]
    tavily_api_key: str | None
    db_path: str
    admin_token: str | None
    allowed_origins: tuple[str, ...]
    daily_ai_cap: int
    trust_proxy: bool
    site_url: str
    static_dir: Path

    def require_gemini_api_key(self) -> str:
        if not self.gemini_api_key:
            raise RuntimeError(
                "Missing GEMINI_API_KEY. Create backend/.env and add a key from Google AI Studio."
            )
        return self.gemini_api_key


def load_settings() -> Settings:
    static_env = os.getenv("STATIC_DIR")
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        gemini_fallback_models=_split_csv(os.getenv("GEMINI_FALLBACK_MODELS", "")),
        tavily_api_key=os.getenv("TAVILY_API_KEY") or None,
        db_path=os.getenv("DB_PATH", "returnguard.db"),
        admin_token=os.getenv("ADMIN_TOKEN") or None,
        allowed_origins=_split_csv(os.getenv("ALLOWED_ORIGINS", "http://localhost:5173")),
        daily_ai_cap=int(os.getenv("DAILY_AI_CAP", "500")),
        trust_proxy=os.getenv("TRUST_PROXY") == "1",
        site_url=os.getenv("SITE_URL", "").rstrip("/"),
        static_dir=Path(static_env) if static_env else _default_static_dir(),
    )


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the active Settings instance, loading from environment on first access."""
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings


def set_settings(new_settings: Settings | None) -> None:
    """Replace (or reset when None) the active Settings instance."""
    global _settings
    _settings = new_settings


@contextmanager
def override_settings(new_settings: Settings) -> Iterator[Settings]:
    """Temporarily replace the active Settings for the duration of a context block."""
    previous = _settings
    set_settings(new_settings)
    try:
        yield new_settings
    finally:
        set_settings(previous)
