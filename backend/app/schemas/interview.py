from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.report import Report

Difficulty = Literal["Easy", "Medium", "Hard"]


class StartRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=80)
    difficulty: Difficulty

    @field_validator("topic")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Topic must not be empty.")
        return v


Language = Literal["python", "javascript", "java"]


class AnswerRequest(BaseModel):
    """`choice` for multiple choice questions, `code` and `language` for coding questions."""

    choice: int | None = Field(default=None, ge=0, le=3, strict=True)
    code: str | None = Field(default=None, max_length=10000)
    language: Language | None = None


class QuestionOut(BaseModel):
    """What the browser may see. Never includes the correct answer."""

    type: Literal["mcq", "code"]
    text: str
    options: list[str] | None = None
    starter: dict[str, str] | None = None


class TopicsResponse(BaseModel):
    topics: list[str]
    difficulties: list[str]
    questions_per_interview: int


class StartResponse(BaseModel):
    session_id: str
    topic: str
    difficulty: str
    question_number: int
    max_questions: int
    question: QuestionOut
    questions: list[QuestionOut]


class AnswerResponse(BaseModel):
    question_number: int
    max_questions: int
    finished: bool
    question: QuestionOut | None


class Answered(BaseModel):
    question: QuestionOut
    choice: int | None = None
    code: str | None = None
    language: str | None = None
    # Filled in only once every question has been answered.
    correct_choice: int | None = None
    explanation: str | None = None


class SessionState(BaseModel):
    session_id: str
    topic: str
    difficulty: str
    question_number: int
    max_questions: int
    finished: bool
    question: QuestionOut | None
    answered: list[Answered]
    questions: list[QuestionOut]
    report: Report | None
    created_at: str
