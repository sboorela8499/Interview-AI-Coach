from fastapi import APIRouter, Depends, Response

from app.api.deps import get_client_id, get_service
from app.core.errors import session_not_found
from app.schemas.interview import (
    AnswerRequest,
    AnswerResponse,
    SessionState,
    StartRequest,
    StartResponse,
)
from app.schemas.report import Report
from app.services.interview_service import InterviewService

router = APIRouter(prefix="/interviews")


@router.post("", response_model=StartResponse, status_code=201)
async def start(
    body: StartRequest,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    return await svc.start(client_id, body.topic, body.difficulty)


@router.get("/{session_id}", response_model=SessionState)
def get_state(
    session_id: str,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    return svc.state(client_id, session_id)


@router.delete("/{session_id}", status_code=204)
def delete(
    session_id: str,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    if not svc.store.delete(session_id, client_id):
        raise session_not_found()
    return Response(status_code=204)


@router.post("/{session_id}/answers", response_model=AnswerResponse)
def answer(
    session_id: str,
    body: AnswerRequest,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    return svc.answer(client_id, session_id, body)


@router.post("/{session_id}/report", response_model=Report)
async def report(
    session_id: str,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    return await svc.report(client_id, session_id)
