from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

ScenarioName = Literal["raise", "new_job"]
Difficulty = Literal["Easy", "Medium", "Hard"]
Status = Literal["open", "agreed", "declined", "ended"]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Spoken = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]


class StartRequest(BaseModel):
    scenario: ScenarioName
    role: Short
    currency: Short  # free text such as "INR lakhs per year"
    current_salary: float = Field(gt=0, le=1e10)
    target_salary: float = Field(gt=0, le=1e10)
    background: str = Field(default="", max_length=1500)
    difficulty: Difficulty = "Medium"

    @model_validator(mode="after")
    def _asks_for_more(self):
        if self.target_salary <= self.current_salary:
            raise ValueError("The salary you want must be higher than your current salary.")
        return self


class MessageRequest(BaseModel):
    text: Spoken


class Message(BaseModel):
    speaker: Literal["them", "you"]
    text: str


class Moment(BaseModel):
    you_said: str
    try_instead: str
    why: str


class Scores(BaseModel):
    preparation: int = Field(ge=0, le=100)
    anchoring: int = Field(ge=0, le=100)
    justification: int = Field(ge=0, le=100)
    confidence: int = Field(ge=0, le=100)
    closing: int = Field(ge=0, le=100)


class ModelFeedback(BaseModel):
    """What we accept from the model."""

    categories: Scores
    summary: str
    strengths: list[str]
    improvements: list[str]
    moments: list[Moment]
    next_time: list[str]


class Category(BaseModel):
    name: str
    score: int


class Feedback(BaseModel):
    score: int
    categories: list[Category]
    summary: str
    strengths: list[str]
    improvements: list[str]
    moments: list[Moment]
    next_time: list[str]
    final_salary: float
    best_possible: float
    captured_percent: int  # share of the available increase that was won


class Negotiation(BaseModel):
    """Stored server side. `ceiling` stays secret until the feedback."""

    id: str
    setup: StartRequest
    ceiling: float
    offer: float
    status: Status = "open"
    messages: list[Message]
    feedback: Feedback | None = None


class NegotiationView(BaseModel):
    """What the browser receives: no ceiling."""

    id: str
    scenario: ScenarioName
    role: str
    currency: str
    current_salary: float
    target_salary: float
    counterpart: str
    offer: float
    status: Status
    turns_left: int
    messages: list[Message]
    feedback: Feedback | None
