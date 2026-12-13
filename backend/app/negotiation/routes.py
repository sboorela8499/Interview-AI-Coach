from functools import lru_cache

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.deps import get_client_id
from app.core.config import get_settings
from app.core.errors import AppError
from app.negotiation.coach import Coach
from app.negotiation.counterpart import Counterpart
from app.negotiation.llm_json import LanguageModel
from app.negotiation.repository import NegotiationRepository
from app.negotiation.schemas import MessageRequest, NegotiationView, StartRequest
from app.negotiation.service import NegotiationService
from app.negotiation.transcription import MAX_AUDIO_BYTES, GroqTranscriber, Transcriber, check_audio
from app.services.groq_client import GroqClient
from app.store.database import shared_database

router = APIRouter(prefix="/negotiations")


@lru_cache
def get_repository() -> NegotiationRepository:
    settings = get_settings()
    repository = NegotiationRepository(shared_database(settings.database))
    if settings.session_ttl_days > 0:
        repository.purge_older_than(settings.session_ttl_days)
    return repository


def get_language_model() -> LanguageModel:
    return GroqClient(get_settings())


def get_transcriber() -> Transcriber:
    return GroqTranscriber(get_settings())


def get_service(
    repository: NegotiationRepository = Depends(get_repository),
    model: LanguageModel = Depends(get_language_model),
) -> NegotiationService:
    return NegotiationService(repository, Counterpart(model), Coach(model))


@router.post("", response_model=NegotiationView, status_code=201)
def start(
    body: StartRequest,
    client_id: str = Depends(get_client_id),
    service: NegotiationService = Depends(get_service),
):
    return service.start(client_id, body)


@router.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    _client_id: str = Depends(get_client_id),
    transcriber: Transcriber = Depends(get_transcriber),
):
    """The audio is sent to the transcriber and not stored."""
    audio = await file.read(MAX_AUDIO_BYTES + 1)
    text = await transcriber.transcribe(check_audio(file.filename or "", audio), audio)
    if not text:
        raise AppError(422, "no_speech", "We didn't hear anything. Try again.")
    return {"text": text[:1500]}


@router.get("/{negotiation_id}", response_model=NegotiationView)
def get(
    negotiation_id: str,
    client_id: str = Depends(get_client_id),
    service: NegotiationService = Depends(get_service),
):
    return service.get(client_id, negotiation_id)


@router.post("/{negotiation_id}/messages", response_model=NegotiationView)
async def say(
    negotiation_id: str,
    body: MessageRequest,
    client_id: str = Depends(get_client_id),
    service: NegotiationService = Depends(get_service),
):
    return await service.say(client_id, negotiation_id, body.text)


@router.post("/{negotiation_id}/feedback", response_model=NegotiationView)
async def feedback(
    negotiation_id: str,
    client_id: str = Depends(get_client_id),
    service: NegotiationService = Depends(get_service),
):
    return await service.feedback(client_id, negotiation_id)
