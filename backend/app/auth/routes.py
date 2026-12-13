import uuid
from typing import Protocol

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, Field

from app.api.deps import get_service
from app.auth.google import GoogleVerifier, IdentityVerifier
from app.auth.tokens import issue_session, read_session
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.negotiation.routes import get_repository
from app.services.interview_service import InterviewService

router = APIRouter(prefix="/auth")


class OwnedData(Protocol):
    def reassign(self, old_owner: str, new_owner: str) -> None: ...


def get_owned_data(
    service: InterviewService = Depends(get_service), negotiations=Depends(get_repository)
) -> list[OwnedData]:
    """Everything that is saved per user. Add new stores here."""
    return [service.store, negotiations]


def get_verifier(settings: Settings = Depends(get_settings)) -> IdentityVerifier:
    return GoogleVerifier(settings.google_client_id)


class SignInRequest(BaseModel):
    credential: str = Field(min_length=1, max_length=5000)
    anonymous_id: str | None = Field(default=None, max_length=64)


class Profile(BaseModel):
    name: str
    email: str


class SignInResponse(BaseModel):
    token: str
    user: Profile


@router.get("/config")
def config(settings: Settings = Depends(get_settings)):
    client_id = settings.google_client_id if settings.auth_enabled else ""
    return {"enabled": settings.auth_enabled, "google_client_id": client_id}


@router.post("/google", response_model=SignInResponse)
def sign_in(
    body: SignInRequest,
    settings: Settings = Depends(get_settings),
    verifier: IdentityVerifier = Depends(get_verifier),
    stores: list[OwnedData] = Depends(get_owned_data),
):
    if not settings.auth_enabled:
        raise AppError(404, "sign_in_disabled", "Sign-in isn't set up.")
    user = verifier.verify(body.credential)
    # Keep what this browser practised before signing in. Only anonymous (UUID) data can move.
    try:
        anonymous = str(uuid.UUID(body.anonymous_id or ""))
    except ValueError:
        anonymous = None
    if anonymous:
        for store in stores:
            store.reassign(anonymous, user.id)
    token = issue_session(user, settings.session_secret, settings.session_days)
    return SignInResponse(token=token, user=Profile(name=user.name, email=user.email))


@router.get("/me", response_model=Profile)
def me(authorization: str = Header(default=""), settings: Settings = Depends(get_settings)):
    user = read_session(authorization.removeprefix("Bearer ").strip(), settings.session_secret)
    return Profile(name=user.name, email=user.email)
