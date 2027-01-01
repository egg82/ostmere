"""An answer to a question, or a change to one: whether it can be given, and giving it (EN30, EN32, EN33). The page shows what this
module would say."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.conditions import Facts
from ..design.facts import KeptFacts
from ..design.records import Question
from ..economy.hands.claims import unlisted_hours
from ..economy.hands.cut_in import unpicked
from ..economy.state import QueuedHours, QueuedTap
from ..story import questions, steps
from ..story.questions import Choice
from ..story.reading import Working
from ..story.state import Said
from . import blanks
from .actions import GiveAnswer, Refusal, Why
from .calendar import since
from .known import Known, Seam
from .save import Save
from .joint import facts_of, taken_in
from .show.desk import desk


@dataclass(frozen=True)
class Given:
    save: Save
    lines: tuple[Said, ...]


def give(save: Save, catalogue: Catalogue, action: GiveAnswer, seam: Seam) -> Given | Refusal:
    """`save` has been brought up to now and visited."""
    question, facts = catalogue.questions.get(action.question), facts_of(save, catalogue, seam)
    if question is None:
        return Refusal(Why.GONE)
    offered = questions.choices(Working(save.story, catalogue, facts, since(save.calendar)), question)
    choice = next((c for c in offered if c.answer.id == action.answer), None)
    refusal = Refusal(Why.GONE) if choice is None else refused(choice, seam.known(save.economy, catalogue), facts)
    if refusal is not None:
        return refusal
    assert choice is not None
    return _given(save, catalogue, question, choice, facts, seam)


def _given(save: Save, catalogue: Catalogue, question: Question, choice: Choice, facts: KeptFacts, seam: Seam) -> Given:
    told = steps.answer(save.story, catalogue, facts, question.id, choice.answer.id, since(save.calendar), blanks.numbers(save, catalogue, seam))
    after = taken_in(_unpicked(save, catalogue, question, facts, seam), catalogue, told, seam)[1]
    return Given(_queued(_named(after, save, catalogue, seam, choice), choice), told.lines)


def _unpicked(save: Save, catalogue: Catalogue, question: Question, facts: KeptFacts, seam: Seam) -> Save:
    """Without the jobs that the answer it takes the place of put into Next and that haven't begun (1192)."""
    was = save.story.answered.get(question.id)
    cards = {card for a in (*question.answers, *question.changes) if was and a.id == was.answer for card in a.queues}
    return replace(save, economy=unpicked(seam.town(save.economy, catalogue, facts), cards)) if cards else save


def _queued(save: Save, choice: Choice) -> Save:
    """Its hours and then its jobs, under what earlier answers put there, over everything else (SC81). An entry that is there already
    stays where it is."""
    economy, queue = save.economy, save.economy.orders.queue
    picked = [isinstance(entry, QueuedHours) or isinstance(entry, QueuedTap) and entry.answered for entry in queue]
    there = {entry.card for entry in queue if isinstance(entry, QueuedTap) and entry.answered}
    first = (*unlisted_hours(economy), *(QueuedTap(card, answered=True) for card in choice.answer.queues if card not in there))
    at = max((n + 1 for n, one in enumerate(picked) if one), default=0)
    return replace(save, economy=replace(economy, orders=replace(economy.orders, queue=(*queue[:at], *first, *queue[at:])))) if first else save


def _named(after: Save, before: Save, catalogue: Catalogue, seam: Seam, choice: Choice) -> Save:
    """What this answer has just left owed goes by its button as the page showed it (455). An earlier answer's claim has its words."""
    taken = {effect.id for effect in choice.cost}
    new = {c for c in after.economy.claims if c.source in taken and not c.words}
    if not new:
        return after
    button = desk(before, catalogue, seam).line(choice.answer.card[0])
    claims = tuple(replace(c, words=button) if c in new else c for c in after.economy.claims)
    return replace(after, economy=replace(after.economy, claims=claims))


def refused(choice: Choice, known: Known, facts: Facts) -> Refusal | None:
    """Why it can't be given now. The sheets' own reason comes before what is short."""
    if choice.grey is not None:
        return Refusal(Why.GREYED, choice.grey)
    if not choice.can:
        return Refusal(Why.NOT_OFFERED)
    short = {store: due - known.store(store, facts).stock for store, due in known.due(choice.cost, facts).items()}
    lacking = tuple((store, by) for store, by in short.items() if by > 0)
    return Refusal(Why.SHORT, short=lacking) if lacking else None
