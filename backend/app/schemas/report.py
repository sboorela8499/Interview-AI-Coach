from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Report(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["Pass", "Fail"]
    strengths: list[str]
    improvements: list[str]
    revise_topics: list[str]


class ModelReport(BaseModel):
    """What we accept from the model. Verdict is derived by the server."""

    score: int
    strengths: list[str]
    improvements: list[str]
    revise_topics: list[str]

    @field_validator("score", mode="before")
    @classmethod
    def _clamp(cls, v):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError("score must be a number")
        return max(0, min(100, round(v)))
