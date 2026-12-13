import uuid
from functools import lru_cache

from fastapi import Header

from app.core.config import get_settings
from app.core.errors import AppError
from app.services.groq_client import GroqClient
from app.services.interview_service import InterviewService
from app.services.question_bank import StaticQuestionBank
from app.store.sqlite_store import SessionStore


@lru_cache
def get_service() -> InterviewService:
    settings = get_settings()
    store = SessionStore(settings.database_path)
    if settings.session_ttl_days > 0:
        store.purge_older_than(settings.session_ttl_days)
    return InterviewService(settings, StaticQuestionBank(), store, GroqClient(settings))


def get_client_id(x_client_id: str = Header(default="")) -> str:
    """Anonymous per-browser id. Separates histories; it is not authentication."""
    try:
        return str(uuid.UUID(x_client_id))
    except ValueError:
        raise AppError(422, "validation_error", "X-Client-Id header must be a UUID.")
