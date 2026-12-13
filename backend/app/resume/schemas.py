from typing import Literal

from pydantic import BaseModel, Field


class Fix(BaseModel):
    section: str
    issue: str
    fix: str
    priority: Literal["High", "Medium", "Low"]
    before: str | None = None
    after: str | None = None


class CategoryScores(BaseModel):
    formatting: int = Field(ge=0, le=100)
    structure: int = Field(ge=0, le=100)
    impact: int = Field(ge=0, le=100)
    clarity: int = Field(ge=0, le=100)
    keywords: int = Field(ge=0, le=100)


class ModelReview(BaseModel):
    """What we accept from the model."""

    is_resume: bool = True
    categories: CategoryScores
    summary: str
    strengths: list[str]
    fixes: list[Fix]


class Category(BaseModel):
    name: str
    score: int


class ResumeReview(BaseModel):
    """What the browser receives."""

    ats_score: int = Field(ge=0, le=100)
    categories: list[Category]
    summary: str
    strengths: list[str]
    fixes: list[Fix]
