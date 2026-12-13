from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_timeout_seconds: float = 60.0
    allowed_origins: str = "http://localhost:3000"
    database_path: str = "data/app.db"
    # Two switches. While off, their settings below are ignored.
    auth_enabled: bool = False  # require Sign in with Google
    postgres_enabled: bool = False  # store data in Postgres instead of the SQLite file
    database_url: str = ""
    google_client_id: str = ""
    session_secret: str = ""
    session_days: int = 30
    questions_per_interview: int = 6
    pass_score: int = 60
    session_ttl_days: int = 0  # 0 keeps history forever

    @field_validator("auth_enabled", "postgres_enabled", mode="before")
    @classmethod
    def _empty_is_off(cls, v):
        return False if v == "" else v

    @model_validator(mode="after")
    def _switched_on_means_configured(self):
        # Refuse to start half set up, rather than run without sign-in or lose data.
        if self.auth_enabled and not self.google_client_id:
            raise ValueError("AUTH_ENABLED=true needs GOOGLE_CLIENT_ID.")
        if self.auth_enabled and len(self.session_secret) < 32:
            raise ValueError("AUTH_ENABLED=true needs SESSION_SECRET with at least 32 characters.")
        if self.postgres_enabled and not self.database_url.startswith(("postgres://", "postgresql://")):
            raise ValueError("POSTGRES_ENABLED=true needs DATABASE_URL, a postgresql:// address.")
        return self

    @property
    def database(self) -> str:
        return self.database_url if self.postgres_enabled else self.database_path

    @property
    def origins(self) -> list[str]:
        # Browsers send origins without a trailing slash, so drop one pasted from the address bar.
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
