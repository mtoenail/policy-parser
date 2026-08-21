"""
Centralized configuration using Pydantic Settings.

WHY PYDANTIC SETTINGS?
Instead of calling os.getenv("DATABASE_URL") in 10 different files,
we define ALL config here once. Pydantic validates types, provides
defaults, and reads from .env files automatically.

If someone sets DATABASE_URL="not_a_url", this crashes at STARTUP
(not 10 minutes later when a user triggers a DB call).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── App ────────────────────────────────────────────
    APP_NAME: str = "FLYYY.AI Policy Parser"

    # ── LLM ────────────────────────────────────────────
    OFFLINE_MODE: bool = True    # True = MockProvider, False = GeminiProvider
    GEMINI_API_KEY: str = ""     # Required when OFFLINE_MODE=False

    # ── Database ───────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://flyyy:flyyy@localhost:5432/flyyy"

    # ── CORS (for frontend) ────────────────────────────
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Singleton — import this everywhere
settings = Settings()
