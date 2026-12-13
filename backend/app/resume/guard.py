"""Stops suggestions that would have the candidate claim something not in the resume.

The prompt asks the model not to do this; this checks that it didn't.
"""

import re

from app.resume.schemas import Fix

# Unambiguous skill names. Suggestions naming one that the resume lacks are dropped.
_SKILLS = (
    "python|java|javascript|typescript|c\\+\\+|c#|golang|kotlin|ruby|php|scala|rust|"
    "react|angular|vue|next\\.js|node\\.js|django|flask|fastapi|spring boot|laravel|"
    "docker|kubernetes|terraform|ansible|jenkins|aws|azure|gcp|linux|git|github actions|"
    "sql|mysql|postgresql|mongodb|redis|kafka|spark|hadoop|airflow|snowflake|"
    "tensorflow|pytorch|scikit-learn|pandas|numpy|machine learning|deep learning|"
    "graphql|rest api|microservices|ci/cd|agile|scrum|jira|figma|tableau|power bi|excel"
)
_SKILL = re.compile(rf"(?<![\w+#])({_SKILLS})(?![\w+#])", re.IGNORECASE)
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]*")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_PLACEHOLDER = re.compile(r"\[[^\]]*\]")


def _flat(text: str) -> str:
    return " ".join(text.lower().split())


class FabricationGuard:
    def __init__(self, resume: str):
        self._resume = _flat(resume)
        self._words = {w.rstrip(".-") for w in _WORD.findall(self._resume)}
        self._numbers = set(_NUMBER.findall(self._resume))
        self._skills = {s.lower() for s in _SKILL.findall(self._resume)}

    def _new_skill(self, text: str) -> bool:
        return any(s.lower() not in self._skills for s in _SKILL.findall(text))

    def _invents_facts(self, rewrite: str) -> bool:
        text = _PLACEHOLDER.sub(" ", rewrite)  # "[number]" is for the candidate to fill in
        if self._new_skill(text) or any(n not in self._numbers for n in _NUMBER.findall(text)):
            return True
        for match in _WORD.finditer(text):
            word = match.group().rstrip(".-")
            before = text[: match.start()].rstrip(" \"'")
            starts_sentence = not before or before[-1] in ".!?:;•|-\n"
            # A capital inside a sentence, or "+"/"#", usually marks a named tool or company.
            named = any(c in "+#" for c in word) or any(c.isupper() for c in word[1:])
            named = named or (word[:1].isupper() and not starts_sentence)
            if named and word.lower() not in self._words:
                return True
        return False

    def clean(self, fixes: list[Fix]) -> list[Fix]:
        safe = []
        for fix in fixes:
            if self._new_skill(f"{fix.issue} {fix.fix}"):
                continue
            before, after = fix.before, fix.after
            if before and after and _flat(before).strip("•-* ") == _flat(after).strip("•-* "):
                continue  # a rewrite that changes nothing points at a problem that isn't there
            if before and _flat(before).strip("•-* ") not in self._resume:
                before = after = None  # not a real quote from the resume
            if after and self._invents_facts(after):
                after = None
            safe.append(fix.model_copy(update={"before": before, "after": after}))
        return safe
