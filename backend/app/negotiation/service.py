import uuid

from app.core.errors import AppError
from app.negotiation.coach import Coach
from app.negotiation.counterpart import Counterpart
from app.negotiation.repository import NegotiationRepository
from app.negotiation.scenarios import SCENARIOS, figure, pick_ceiling
from app.negotiation.schemas import Message, Negotiation, NegotiationView, StartRequest

MAX_TURNS = 8


def _turns_left(n: Negotiation) -> int:
    if n.status != "open":
        return 0
    return MAX_TURNS - sum(m.speaker == "you" for m in n.messages)


def view(n: Negotiation) -> NegotiationView:
    s = n.setup
    return NegotiationView(
        id=n.id,
        scenario=s.scenario,
        role=s.role,
        currency=s.currency,
        current_salary=s.current_salary,
        target_salary=s.target_salary,
        counterpart=SCENARIOS[s.scenario].counterpart,
        offer=n.offer,
        status=n.status,
        turns_left=_turns_left(n),
        messages=n.messages,
        feedback=n.feedback,
    )


class NegotiationService:
    def __init__(self, repository: NegotiationRepository, counterpart: Counterpart, coach: Coach):
        self._repository = repository
        self._counterpart = counterpart
        self._coach = coach

    def start(self, client_id: str, setup: StartRequest) -> NegotiationView:
        scenario = SCENARIOS[setup.scenario]
        ceiling = pick_ceiling(setup)
        offer = scenario.opening_offer(setup.current_salary, ceiling)
        opening = scenario.opening_line.format(
            role=setup.role, offer=figure(offer), currency=setup.currency
        )
        n = Negotiation(
            id=str(uuid.uuid4()),
            setup=setup,
            ceiling=ceiling,
            offer=offer,
            messages=[Message(speaker="them", text=opening)],
        )
        self._repository.save(client_id, n)
        return view(n)

    def _load(self, client_id: str, negotiation_id: str) -> Negotiation:
        n = self._repository.get(client_id, negotiation_id)
        if n is None:
            raise AppError(404, "negotiation_not_found", "This practice wasn't found. Start a new one.")
        return n

    def get(self, client_id: str, negotiation_id: str) -> NegotiationView:
        return view(self._load(client_id, negotiation_id))

    async def say(self, client_id: str, negotiation_id: str, text: str) -> NegotiationView:
        n = self._load(client_id, negotiation_id)
        if n.status != "open":
            raise AppError(409, "negotiation_finished", "This negotiation has ended.")
        n.messages.append(Message(speaker="you", text=text))
        last = _turns_left(n) == 0
        # Saved only after the reply arrives, so a failed call can simply be sent again.
        turn = await self._counterpart.respond(n, is_last_turn=last)
        n.messages.append(Message(speaker="them", text=turn.reply))
        n.offer = turn.offer
        n.status = "ended" if last and turn.status == "open" else turn.status
        self._repository.save(client_id, n)
        return view(n)

    async def feedback(self, client_id: str, negotiation_id: str) -> NegotiationView:
        n = self._load(client_id, negotiation_id)
        if n.feedback is None:
            if not any(m.speaker == "you" for m in n.messages):
                raise AppError(409, "nothing_to_review", "Reply at least once before asking for feedback.")
            if n.status == "open":
                n.status = "ended"
            n.feedback = await self._coach.review(n)
            self._repository.save(client_id, n)
        return view(n)
