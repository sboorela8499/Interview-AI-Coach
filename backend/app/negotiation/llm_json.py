"""Ask a model for JSON of a given shape, with one retry."""

import json
import logging
from typing import Callable, Protocol, TypeVar

from pydantic import BaseModel

from app.core.errors import AppError

log = logging.getLogger("app.negotiation")
T = TypeVar("T", bound=BaseModel)

_RETRY_NOTE = "\n\nYour previous reply was not acceptable. Return ONLY a JSON object that follows every rule."


class LanguageModel(Protocol):
    async def complete(self, system: str, user: str, temperature: float = 0.2) -> str: ...


async def ask_json(
    model: LanguageModel,
    system: str,
    user: str,
    schema: type[T],
    temperature: float,
    check: Callable[[T], None] = lambda _: None,
) -> T:
    for attempt in range(2):
        raw = await model.complete(system + (_RETRY_NOTE if attempt else ""), user, temperature=temperature)
        try:
            start, end = raw.find("{"), raw.rfind("}")
            if start == -1 or end == -1:
                raise ValueError("no JSON object")
            parsed = schema.model_validate(json.loads(raw[start : end + 1]))
            check(parsed)
            return parsed
        except ValueError as e:  # includes pydantic and JSON errors
            log.warning("Unusable model reply (attempt %d): %s", attempt + 1, type(e).__name__)
    raise AppError(502, "negotiation_invalid", "The AI didn't answer properly. Try again.")
