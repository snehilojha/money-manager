"""Application configuration via pydantic-settings.

All environment variables are typed and validated at startup.
The app refuses to start if required vars are missing.
"""

from enum import Enum
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvironmentType(str, Enum):
    """Supported deployment environments."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str

    # Redis
    redis_url: str

    # JWT
    jwt_private_key_path: str = "./keys/private.pem"
    jwt_public_key_path: str = "./keys/public.pem"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 30

    # OpenAI (optional — LLM fallback layer)
    openai_api_key: str = "sk-placeholder"
    openai_model: str = "gpt-4o-mini"

    # Parser
    parser_llm_confidence_threshold: float = 0.75

    # App
    environment: EnvironmentType = EnvironmentType.DEVELOPMENT
    allowed_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, v: str) -> str:
        """Validate that allowed_origins is a non-empty string."""
        if not v or not v.strip():
            raise ValueError("ALLOWED_ORIGINS must not be empty")
        return v

    @property
    def origins_list(self) -> list[str]:
        """Return allowed origins as a list split by comma."""
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == EnvironmentType.DEVELOPMENT

    @property
    def jwt_private_key(self) -> str:
        """Read and return the JWT private key contents."""
        path = Path(self.jwt_private_key_path)
        if not path.exists():
            raise FileNotFoundError(
                f"JWT private key not found at {path}. "
                "Generate with: openssl genrsa -out private.pem 2048"
            )
        return path.read_text(encoding="utf-8")

    @property
    def jwt_public_key(self) -> str:
        """Read and return the JWT public key contents."""
        path = Path(self.jwt_public_key_path)
        if not path.exists():
            raise FileNotFoundError(
                f"JWT public key not found at {path}. "
                "Generate with: openssl rsa -in private.pem -pubout -out public.pem"
            )
        return path.read_text(encoding="utf-8")


def get_settings() -> Settings:
    """Create and return a Settings instance.

    Raises ValidationError if required env vars are missing.
    """
    return Settings()  # type: ignore[call-arg]
