from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.api.deps import get_client_id
from app.core.config import get_settings
from app.resume.extractors import MAX_FILE_BYTES, ResumeTextReader, default_reader
from app.resume.reviewer import LanguageModel, ResumeReviewer
from app.resume.schemas import ResumeReview
from app.services.groq_client import GroqClient

router = APIRouter(prefix="/resume")


def get_language_model() -> LanguageModel:
    return GroqClient(get_settings())


def get_reader() -> ResumeTextReader:
    return default_reader()


def get_reviewer(model: LanguageModel = Depends(get_language_model)) -> ResumeReviewer:
    return ResumeReviewer(model)


@router.post("/review", response_model=ResumeReview)
async def review(
    file: UploadFile = File(...),
    _client_id: str = Depends(get_client_id),
    reader: ResumeTextReader = Depends(get_reader),
    reviewer: ResumeReviewer = Depends(get_reviewer),
):
    """Nothing is stored: the file is read, reviewed and discarded."""
    data = await file.read(MAX_FILE_BYTES + 1)  # one extra byte reveals an oversized file
    text = await run_in_threadpool(reader.read, file.filename or "", data)
    return await reviewer.review(text)
