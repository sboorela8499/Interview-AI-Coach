from fastapi import APIRouter, Depends

from app.api.deps import get_service
from app.schemas.interview import TopicsResponse
from app.services.interview_service import InterviewService
from app.services.question_generator import DIFFICULTIES, TOPICS

router = APIRouter()


@router.get("/topics", response_model=TopicsResponse)
def topics(svc: InterviewService = Depends(get_service)):
    return TopicsResponse(
        topics=TOPICS,
        difficulties=DIFFICULTIES,
        questions_per_interview=svc.s.questions_per_interview,
    )
