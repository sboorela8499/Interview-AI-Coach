from fastapi import APIRouter, Depends

from app.api.deps import get_service
from app.schemas.interview import TopicsResponse
from app.services.interview_service import InterviewService

router = APIRouter()


@router.get("/topics", response_model=TopicsResponse)
def topics(svc: InterviewService = Depends(get_service)):
    return TopicsResponse(
        topics=svc.bank.topics(),
        difficulties=svc.bank.difficulties(),
        questions_per_interview=svc.s.questions_per_interview,
    )
