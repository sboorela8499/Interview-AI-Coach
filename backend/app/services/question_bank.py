import json
import random
import re
from pathlib import Path
from typing import Protocol

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "questions.json"
CODING_TOPIC = "DSA"


class QuestionProvider(Protocol):
    def topics(self) -> list[str]: ...
    def difficulties(self) -> list[str]: ...
    def pick(self, topic: str, difficulty: str, count: int) -> list[dict]: ...
    def all(self) -> list[tuple[str, str, str]]: ...


def _snake(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()


def starter_code(name: str, params: str, java_signature: str) -> dict[str, str]:
    return {
        "python": f"def {_snake(name)}({_snake(params)}):\n    # Write your solution here\n    pass\n",
        "javascript": f"function {name}({params}) {{\n  // Write your solution here\n}}\n",
        "java": (
            "import java.util.*;\n\nclass Solution {\n"
            f"    public {java_signature} {{\n        // Write your solution here\n    }}\n}}\n"
        ),
    }


class StaticQuestionBank:
    """MVP provider: reads a fixed JSON file. An AI provider can replace this later.

    Coding topic entries are [text, function, params, java signature].
    All other entries are [text, [correct, wrong, wrong, wrong], concept, explanation].
    """

    def __init__(self, path: Path = DATA_FILE):
        with open(path, encoding="utf-8") as f:
            self._data: dict[str, dict[str, list[list]]] = json.load(f)

    def topics(self) -> list[str]:
        return list(self._data.keys())

    def difficulties(self) -> list[str]:
        return ["Easy", "Medium", "Hard"]

    def pick(self, topic: str, difficulty: str, count: int) -> list[dict]:
        pool = self._data[topic][difficulty]
        return [self._build(topic, entry) for entry in random.sample(pool, min(count, len(pool)))]

    @staticmethod
    def _build(topic: str, entry: list) -> dict:
        if topic == CODING_TOPIC:
            text, name, params, java = entry
            return {"type": "code", "text": text, "starter": starter_code(name, params, java)}
        text, options, concept, explanation = entry
        shuffled = random.sample(options, len(options))
        return {
            "type": "mcq",
            "text": text,
            "options": shuffled,
            "correct": shuffled.index(options[0]),
            "concept": concept,
            "explanation": explanation,
        }

    def all(self) -> list[tuple[str, str, str]]:
        """Every question as (topic, difficulty, text). Answers are not included."""
        return [
            (topic, difficulty, entry[0])
            for topic, levels in self._data.items()
            for difficulty, entries in levels.items()
            for entry in entries
        ]
