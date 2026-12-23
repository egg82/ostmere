"""An answer to a question, or a change to one: whether it can be given, and giving it (EN30, EN32, EN33). The page shows what this
module would say."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.conditions import Facts
from ..design.effects import Effect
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
    told = steps.answer(save.story, catalogue, facts, action.question, action.answer, since(save.calendar),
                        blanks.numbers(save, catalogue, seam))
    assert choice is not None
    button = desk(save, catalogue, seam).line(choice.answer.card[0]) if choice.cost else ""
    return Given(_named(taken_in(save, catalogue, told, seam)[1], choice.cost, button), told.lines)


def _named(save: Save, cost: tuple[Effect, ...], button: str) -> Save:
    """What this answer has just left owed goes by its button (455). An earlier answer's claim has its words already."""
    taken = {effect.id for effect in cost}
    claims = tuple(replace(c, words=button) if c.source in taken and not c.words else c for c in save.economy.claims)
    return replace(save, economy=replace(save.economy, claims=claims))


def refused(choice: Choice, known: Known, facts: Facts) -> Refusal | None:
    """Why it can't be given now. The sheets' own reason comes before what is short."""
    if choice.grey is not None:
        return Refusal(Why.GREYED, choice.grey)
    if not choice.can:
        return Refusal(Why.NOT_OFFERED)
    short = {store: due - known.store(store, facts).stock for store, due in known.due(choice.cost, facts).items()}
    lacking = tuple((store, by) for store, by in short.items() if by > 0)
    return Refusal(Why.SHORT, short=lacking) if lacking else None
