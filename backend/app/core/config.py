from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_timeout_seconds: float = 60.0
    allowed_origins: str = "http://localhost:3000"
    database_path: str = "data/app.db"
    questions_per_interview: int = 6
    pass_score: int = 60
    session_ttl_days: int = 0  # 0 keeps history forever

    @property
    def origins(self) -> list[str]:
        # Browsers send origins without a trailing slash, so drop one pasted from the address bar.
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
