"""Questions are written by the model for each interview. Nothing is preset."""

import json
import logging
import random
import re
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, ValidationError, field_validator, model_validator

from app.core.errors import questions_invalid

log = logging.getLogger("app.questions")

TOPICS = ["Python", "SQL", "Java", "DSA", "System Design"]
DIFFICULTIES = ["Easy", "Medium", "Hard"]
CODING_TOPIC = "DSA"

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,59}$")]


_FENCE = re.compile(r"^[ \t]*```[\w+-]*[ \t]*(\n|$)", re.MULTILINE)
# "A) ..." and "B) ..." lines inside a question would not match the shuffled options.
_LISTED_OPTIONS = re.compile(r"^\s*A[).]\s.*?^\s*B[).]\s", re.MULTILINE | re.DOTALL)


def _strip_fences(value):
    return _FENCE.sub("", value).replace("`", "") if isinstance(value, str) else value


class _Mcq(BaseModel):
    question: Text
    correct_answer: Text
    wrong_answers: list[Text] = Field(min_length=3, max_length=3)
    concept: Text
    explanation: Text

    @field_validator("question", "correct_answer", "explanation", mode="before")
    @classmethod
    def _plain(cls, v):
        return _strip_fences(v)

    @field_validator("wrong_answers", mode="before")
    @classmethod
    def _plain_list(cls, v):
        return [_strip_fences(x) for x in v] if isinstance(v, list) else v

    @field_validator("question")
    @classmethod
    def _no_listed_options(cls, v: str) -> str:
        if _LISTED_OPTIONS.search(v):
            raise ValueError("question must not list the options")
        return v

    @model_validator(mode="after")
    def _distinct(self):
        options = [self.correct_answer, *self.wrong_answers]
        if len({o.lower() for o in options}) != 4:
            raise ValueError("options must be different")
        return self


class _Coding(BaseModel):
    question: Text
    function_name: Identifier
    parameters: list[Identifier] = Field(max_length=6)
    java_signature: Text

    @field_validator("java_signature")
    @classmethod
    def _one_line(cls, v: str) -> str:
        if any(c in v for c in "{};\n"):
            raise ValueError("java_signature must be a bare method signature")
        return v


_COMMON = """You write technical interview questions.
Return ONE JSON object and nothing else: {"questions": [ ... ]}.
Every question must be different from the others and test a different concept.
Plain text only: no markdown, no backticks, no code fences.
When a question includes code, put it on its own lines with real indentation."""

MCQ_PROMPT = _COMMON + """
Each item is a multiple choice question with exactly these keys:
{"question": <string>, "correct_answer": <string>, "wrong_answers": [<3 strings>],
 "concept": <short concept name>, "explanation": <one sentence on why the answer is correct>}
Exactly one option may be correct, and it must be unambiguously correct.
Wrong answers must be plausible and about as long as the correct one.
Never list or label the options inside "question"; they are shown separately and shuffled."""

CODING_PROMPT = _COMMON + """
Each item is a coding problem with exactly these keys:
{"question": <title, statement and one example input and output, separated by newlines>,
 "function_name": <camelCase identifier>, "parameters": [<parameter names>],
 "java_signature": <Java method signature without access modifier or braces,
                    for example: int[] twoSum(int[] nums, int target)>}
Use only arrays, strings, numbers, booleans and lists as parameter and return types."""


def _snake(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()


def starter_code(name: str, params: list[str], java_signature: str) -> dict[str, str]:
    return {
        "python": (
            f"def {_snake(name)}({', '.join(_snake(p) for p in params)}):\n"
            "    # Write your solution here\n    pass\n"
        ),
        "javascript": f"function {name}({', '.join(params)}) {{\n  // Write your solution here\n}}\n",
        "java": (
            "import java.util.*;\n\nclass Solution {\n"
            f"    public {java_signature} {{\n        // Write your solution here\n    }}\n}}\n"
        ),
    }


def _parse(raw: str, coding: bool, count: int) -> list[dict]:
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object")
    items = json.loads(raw[start : end + 1])["questions"]
    model = _Coding if coding else _Mcq
    parsed = [model.model_validate(item) for item in items[:count]]
    if len(parsed) != count or len({p.question.lower() for p in parsed}) != count:
        raise ValueError("wrong number of distinct questions")

    if coding:
        return [
            {
                "type": "code",
                "text": p.question,
                "starter": starter_code(p.function_name, p.parameters, p.java_signature),
            }
            for p in parsed
        ]
    questions = []
    for p in parsed:
        options = random.sample([p.correct_answer, *p.wrong_answers], 4)
        questions.append(
            {
                "type": "mcq",
                "text": p.question,
                "options": options,
                "correct": options.index(p.correct_answer),
                "concept": p.concept,
                "explanation": p.explanation,
            }
        )
    return questions


async def generate_questions(
    client, topic: str, difficulty: str, count: int, avoid: list[str]
) -> list[dict]:
    coding = topic == CODING_TOPIC
    subject = "data structures and algorithms" if coding else topic
    user = (
        f"Write {count} {difficulty} questions about {subject}.\n"
        f"Variation seed: {random.randrange(10**6)}. Pick less obvious subtopics as well as core ones."
    )
    if avoid:
        user += "\nThe candidate has already seen these, so do not repeat them:\n- " + "\n- ".join(avoid)

    for attempt in range(2):
        raw = await client.complete(CODING_PROMPT if coding else MCQ_PROMPT, user, temperature=1.0)
        try:
            return _parse(raw, coding, count)
        except (ValueError, ValidationError, KeyError, TypeError) as e:
            log.warning("Invalid questions from model (attempt %d): %s", attempt + 1, type(e).__name__)
    raise questions_invalid()
