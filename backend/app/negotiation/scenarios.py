"""Each kind of negotiation. To add one, add a Scenario here and a name in schemas."""

import random
from dataclasses import dataclass

from app.negotiation.schemas import StartRequest


@dataclass(frozen=True)
class Scenario:
    counterpart: str
    briefing: str
    opening_share: float  # how much of the available increase is offered up front
    opening_line: str  # may use {role}, {offer}, {currency}

    def opening_offer(self, current: float, ceiling: float) -> float:
        return _tidy(current + (ceiling - current) * self.opening_share)


SCENARIOS = {
    "raise": Scenario(
        counterpart="Your manager",
        briefing=(
            "You are the candidate's manager. They asked for this meeting to discuss a raise. "
            "You value them but have a limited budget and need reasons you can defend."
        ),
        opening_share=0.0,
        opening_line=(
            "Thanks for setting up this time. I understand you wanted to talk about your "
            "compensation as our {role}. What's on your mind?"
        ),
    ),
    "new_job": Scenario(
        counterpart="Recruiter",
        briefing=(
            "You are the hiring company's recruiter. The candidate passed the interviews and you "
            "have made an offer. You want them to join without paying more than necessary."
        ),
        opening_share=0.3,
        opening_line=(
            "Congratulations, we'd love to have you join us as {role}. We're offering {offer} "
            "{currency}. How does that sound to you?"
        ),
    ),
}

# The most the other side can pay, as a share of the increase the candidate wants.
_FLEXIBILITY = {"Easy": (1.0, 1.1), "Medium": (0.75, 0.95), "Hard": (0.5, 0.75)}
_MAX_INCREASE = 0.6  # no employer in this exercise goes beyond +60%


def _tidy(value: float) -> float:
    return float(f"{value:.4g}")


def pick_ceiling(setup: StartRequest) -> float:
    wanted = setup.target_salary - setup.current_salary
    increase = wanted * random.uniform(*_FLEXIBILITY[setup.difficulty])
    return _tidy(setup.current_salary + min(increase, setup.current_salary * _MAX_INCREASE))


def figure(value: float) -> str:
    return f"{value:,.2f}".rstrip("0").rstrip(".")
