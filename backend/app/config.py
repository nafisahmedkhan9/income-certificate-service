"""Application configuration, read from environment variables or backend/.env."""

import logging
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
MIN_SECRET_LENGTH = 32

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    environment: Literal["development", "production"] = "development"
    jwt_secret: str = Field(default="", repr=False)
    jwt_expire_minutes: int = Field(default=60, ge=1, le=24 * 60)
    data_dir: Path = Path("data")
    seed_demo_data: bool = True
    allowed_origins: str = "http://localhost:5173"
    # Optional. Without a key, AI assistance uses only the rule-based checks.
    groq_api_key: str = Field(default="", repr=False)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    chat_model: str = "openai/gpt-oss-120b"

    @model_validator(mode="after")
    def _resolve(self) -> Self:
        if not self.jwt_secret and not self.is_production:
            logger.warning("JWT_SECRET is not set; using a temporary secret for this process.")
            self.jwt_secret = secrets.token_urlsafe(48)
        if len(self.jwt_secret) < MIN_SECRET_LENGTH:
            raise ValueError(f"JWT_SECRET must be at least {MIN_SECRET_LENGTH} characters")
        if "*" in self.origins:
            raise ValueError("ALLOWED_ORIGINS must list exact origins, not '*'")
        self.data_dir = (BACKEND_DIR / self.data_dir).resolve()
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def database_path(self) -> Path:
        return self.data_dir / "sevasetu.db"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"


@lru_cache
def get_settings() -> Settings:
    return Settings()
