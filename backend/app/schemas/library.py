from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.interview import Difficulty


class SessionSummary(BaseModel):
    session_id: str
    topic: str
    difficulty: str
    status: Literal["in_progress", "awaiting_report", "completed"]
    answered: int
    max_questions: int
    score: int | None
    verdict: str | None
    created_at: str


class BankQuestion(BaseModel):
    topic: str
    difficulty: str
    question: str


class BookmarkRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    topic: str = Field(min_length=1, max_length=80)
    difficulty: Difficulty


class Bookmark(BankQuestion):
    id: str
    created_at: str


class TopicAverage(BaseModel):
    name: str
    average: int
    count: int


class ScorePoint(BaseModel):
    session_id: str
    topic: str
    score: int
    created_at: str


class Stats(BaseModel):
    total_sessions: int
    completed: int
    questions_answered: int
    average_score: int | None
    best_score: int | None
    pass_rate: int | None
    streak_days: int
    trend: list[ScorePoint]
    by_topic: list[TopicAverage]
    by_difficulty: list[TopicAverage]
    revise_topics: list[str]
