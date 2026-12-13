import uuid
from functools import lru_cache

from fastapi import Depends, Header

from app.auth.tokens import read_session
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.services.groq_client import GroqClient
from app.services.interview_service import InterviewService
from app.store.database import shared_database
from app.store.sqlite_store import SessionStore


@lru_cache
def get_service() -> InterviewService:
    settings = get_settings()
    store = SessionStore(shared_database(settings.database))
    if settings.session_ttl_days > 0:
        store.purge_older_than(settings.session_ttl_days)
    return InterviewService(settings, store, GroqClient(settings))


def get_client_id(
    x_client_id: str = Header(default=""),
    authorization: str = Header(default=""),
    settings: Settings = Depends(get_settings),
) -> str:
    """Who owns the data: the signed-in user, or, without sign-in, an anonymous browser id."""
    if settings.auth_enabled:
        token = authorization.removeprefix("Bearer ").strip()
        return read_session(token, settings.session_secret).id
    try:
        return str(uuid.UUID(x_client_id))
    except ValueError:
        raise AppError(422, "validation_error", "X-Client-Id header must be a UUID.")
