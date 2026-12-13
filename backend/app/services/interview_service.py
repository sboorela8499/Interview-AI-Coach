import uuid

from app.core.config import Settings
from app.core.errors import (
    AppError,
    interview_finished,
    interview_not_finished,
    session_not_found,
)
from app.schemas.interview import (
    Answered,
    AnswerRequest,
    AnswerResponse,
    QuestionOut,
    SessionState,
    StartResponse,
)
from app.schemas.report import Report
from app.services import report_service
from app.services.question_generator import TOPICS, generate_questions
from app.store.sqlite_store import SessionStore


def _public(question: dict) -> QuestionOut:
    return QuestionOut(**{k: question.get(k) for k in ("type", "text", "options", "starter")})


def _check_answer(question: dict, body: AnswerRequest) -> dict:
    if question["type"] == "mcq":
        if body.choice is None:
            raise AppError(422, "validation_error", "Choose one of the options.")
        return {"choice": body.choice}
    if not (body.code and body.code.strip()) or body.language is None:
        raise AppError(422, "validation_error", "Write your code before submitting.")
    return {"code": body.code, "language": body.language}


class InterviewService:
    def __init__(self, settings: Settings, store: SessionStore, groq):
        self.s = settings
        self.store = store
        self.groq = groq

    def _load(self, session_id: str, client_id: str) -> dict:
        session = self.store.get(session_id, client_id)
        if session is None:
            raise session_not_found()
        return session

    def seen_questions(self, client_id: str) -> list[tuple[str, str, str]]:
        """Every question this browser has been asked, newest first, as (topic, difficulty, text)."""
        seen: dict[str, tuple[str, str, str]] = {}
        for s in self.store.list_sessions(client_id):
            for q in s["questions"]:
                seen.setdefault(q["text"], (s["topic"], s["difficulty"], q["text"]))
        return list(seen.values())

    async def start(self, client_id: str, topic: str, difficulty: str) -> StartResponse:
        if topic not in TOPICS:
            raise AppError(422, "validation_error", f"topic: must be one of {TOPICS}")
        avoid = [text.split("\n")[0][:150] for t, _, text in self.seen_questions(client_id) if t == topic]
        questions = await generate_questions(
            self.groq, topic, difficulty, self.s.questions_per_interview, avoid[:30]
        )
        session_id = str(uuid.uuid4())
        self.store.create(session_id, client_id, topic, difficulty, questions)
        return StartResponse(
            session_id=session_id,
            topic=topic,
            difficulty=difficulty,
            question_number=1,
            max_questions=len(questions),
            question=_public(questions[0]),
            questions=[_public(q) for q in questions],
        )

    def answer(self, client_id: str, session_id: str, body: AnswerRequest) -> AnswerResponse:
        session = self._load(session_id, client_id)
        questions, answers = session["questions"], session["answers"]
        if len(answers) >= len(questions):
            raise interview_finished()
        answer = _check_answer(questions[len(answers)], body)
        if not self.store.add_answer(session_id, len(answers), answer):
            raise interview_finished()  # a concurrent request already took this slot
        done = len(answers) + 1
        finished = done >= len(questions)
        return AnswerResponse(
            question_number=len(questions) if finished else done + 1,
            max_questions=len(questions),
            finished=finished,
            question=None if finished else _public(questions[done]),
        )

    def state(self, client_id: str, session_id: str) -> SessionState:
        s = self._load(session_id, client_id)
        questions, answers = s["questions"], s["answers"]
        finished = len(answers) >= len(questions)
        return SessionState(
            session_id=s["id"],
            topic=s["topic"],
            difficulty=s["difficulty"],
            question_number=len(questions) if finished else len(answers) + 1,
            max_questions=len(questions),
            finished=finished,
            question=None if finished else _public(questions[len(answers)]),
            answered=[
                Answered(
                    question=_public(q),
                    correct_choice=q.get("correct") if finished else None,
                    explanation=q.get("explanation") if finished else None,
                    **a,
                )
                for q, a in zip(questions, answers)
            ],
            questions=[_public(q) for q in questions],
            report=s["report"],
            created_at=s["created_at"],
        )

    async def report(self, client_id: str, session_id: str) -> Report:
        s = self._load(session_id, client_id)
        if len(s["answers"]) < len(s["questions"]):
            raise interview_not_finished()
        if s["report"] is not None:
            return s["report"]
        report = await report_service.generate_report(
            self.groq, self.s, s["topic"], s["difficulty"], s["questions"], s["answers"]
        )
        self.store.save_report(session_id, report)
        return report
