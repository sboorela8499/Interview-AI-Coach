import uuid

from fastapi import APIRouter, Depends, Response

from app.api.deps import get_client_id, get_service
from app.core.errors import AppError
from app.schemas.library import BankQuestion, Bookmark, BookmarkRequest, SessionSummary, Stats
from app.services.interview_service import InterviewService
from app.services.stats_service import build_stats

router = APIRouter()


def _summary(s: dict) -> SessionSummary:
    report, answered, total = s["report"], len(s["answers"]), len(s["questions"])
    status = "completed" if report else "awaiting_report" if answered >= total else "in_progress"
    return SessionSummary(
        session_id=s["id"],
        topic=s["topic"],
        difficulty=s["difficulty"],
        status=status,
        answered=answered,
        max_questions=total,
        score=report.score if report else None,
        verdict=report.verdict if report else None,
        created_at=s["created_at"],
    )


@router.get("/sessions", response_model=list[SessionSummary])
def sessions(
    client_id: str = Depends(get_client_id), svc: InterviewService = Depends(get_service)
):
    return [_summary(s) for s in svc.store.list_sessions(client_id)]


@router.get("/stats", response_model=Stats)
def stats(client_id: str = Depends(get_client_id), svc: InterviewService = Depends(get_service)):
    return build_stats(svc.store.list_sessions(client_id), svc.s.pass_score)


@router.get("/questions", response_model=list[BankQuestion])
def questions(
    client_id: str = Depends(get_client_id), svc: InterviewService = Depends(get_service)
):
    """Questions this browser has been asked."""
    return [
        BankQuestion(topic=t, difficulty=d, question=q) for t, d, q in svc.seen_questions(client_id)
    ]


@router.get("/bookmarks", response_model=list[Bookmark])
def bookmarks(
    client_id: str = Depends(get_client_id), svc: InterviewService = Depends(get_service)
):
    return svc.store.list_bookmarks(client_id)


@router.post("/bookmarks", response_model=Bookmark, status_code=201)
def add_bookmark(
    body: BookmarkRequest,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    if (body.topic, body.difficulty, body.question) not in svc.seen_questions(client_id):
        raise AppError(422, "validation_error", "Only questions you were asked can be bookmarked.")
    return svc.store.add_bookmark(
        str(uuid.uuid4()), client_id, body.topic, body.difficulty, body.question
    )


@router.delete("/bookmarks/{bookmark_id}", status_code=204)
def delete_bookmark(
    bookmark_id: str,
    client_id: str = Depends(get_client_id),
    svc: InterviewService = Depends(get_service),
):
    if not svc.store.delete_bookmark(bookmark_id, client_id):
        raise AppError(404, "bookmark_not_found", "That bookmark no longer exists.")
    return Response(status_code=204)
