"""An answer to a question, or a change to one: whether it can be given, giving it, and the jobs that start with it (EN30, EN32, EN33). The
page shows what this module would say."""
from collections.abc import Mapping
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.cards import ByParty, Card
from ..design.conditions import ALWAYS, Fact, Facts, atoms_of
from ..design.facts import KeptFacts
from ..design.ids import PLAYER
from ..design.records import Question
from ..design.until_change.same import Same
from ..economy.cardlife.parties import party_now
from ..economy.cards import Wait, asks, goes_now, is_open, state_of, waits
from ..economy.hands.claims import unlisted_hours
from ..economy.hands.cut_in import unpicked
from ..economy.stages import between, players_start, reached, sent_by_next
from ..economy.state import QueuedHours, QueuedTap
from ..economy.stores import Town
from ..engine.core.ids import AnswerId, OfferId, StoreId
from ..story import questions, steps
from ..story.questions import Choice
from ..story.reading import Working
from ..story.state import Said
from . import blanks
from .actions import GiveAnswer, Refusal, Why
from .calendar import since
from .known import Known, Seam
from .save import Save
from .joint import facts_of, facts_with, taken_in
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
    told = _told(save, catalogue, question, choice, facts, seam)
    after = taken_in(_unpicked(save, catalogue, question, facts, seam), catalogue, told, seam)[1]
    return Given(_queued(_named(after, save, catalogue, seam, choice), choice), told.lines)


def _told(save: Save, catalogue: Catalogue, question: Question, choice: Choice, facts: KeptFacts, seam: Seam) -> steps.Told:
    return steps.answer(save.story, catalogue, facts, question.id, choice.answer.id, since(save.calendar), blanks.numbers(save, catalogue, seam))


@dataclass(frozen=True)
class Starts:
    """What one stage of the jobs that start with an answer takes."""

    takes: Mapping[StoreId, int]
    stages_left: int | None
    """None: the job has no last one."""


def starts(save: Save, catalogue: Catalogue, question: Question, choice: Choice, town: Town, seam: Seam) -> Starts | None:
    """None: nothing starts by itself, or what does takes nothing. It is an answer that can be given, or only is short of its own cost, and `town` is the save's own. What only the stores hold back is in it."""
    may = _MAY_START.of(catalogue, lambda: _may_start(catalogue)).get((question.id, choice.answer.id), ())
    if not may:
        return None
    facts = facts_of(save, catalogue, seam)
    after = _queued(_unpicked(save, catalogue, question, facts, seam), choice)
    told = _told(save, catalogue, question, choice, facts, seam).story
    then = replace(town, economy=after.economy, facts=facts_with(save, told, catalogue, seam))
    jobs = [(card, took) for card in may if not _goes_alone(town, card) and _goes_alone(then, card) and (took := asks(then, card, goes_now(then, card)))]
    takes: dict[StoreId, int] = {}
    for store, n in (row for _, took in jobs for row in took.items()):
        takes[store] = takes.get(store, 0) + n
    if not jobs:
        return None
    first = jobs[0][0]
    return Starts(takes, first.stages and first.stages - reached(state_of(then.economy, first.id), first))


def _goes_alone(town: Town, card: Card) -> bool:
    """Its next stage starts with no press, now or once the stores and its own people are free, and doesn't take the player out."""
    if not is_open(town, card) or not between(state_of(town.economy, card.id), card):
        return False
    may = {Wait.PILE, *((Wait.TAP,) if sent_by_next(town.economy, card) else ())}
    if isinstance(card.doer, ByParty):
        if PLAYER in ((trip := goes_now(town, card)) and trip.people or card.doer.if_empty):
            return False
        if not (card.at_dawn or card.at_share or party_now(town, card).unsent):
            may.add(Wait.PARTY)
    return may.issuperset(waits(town, card))


def _may_start(catalogue: Catalogue) -> Mapping[tuple[OfferId, AnswerId], tuple[Card, ...]]:
    """For each answer the jobs with a price that it puts into Next, or that read a state it sets and wait for no press of the player's."""
    priced = [card for card in catalogue.cards.values() if any(n for case in card.inputs for n in case.value.values())]
    reads = {card.id: {atom.name for of in (card.when, *card.needs.values(), card.doer.waits if isinstance(card.doer, ByParty) else ALWAYS)
                       for atom in atoms_of(of) if atom.fact is Fact.STATE}
             for card in priced if not players_start(card) and not (isinstance(card.doer, ByParty) and PLAYER in card.doer.if_empty)}
    any_read = {name for names in reads.values() for name in names}
    found = {(q.id, a.id): tuple(c for c in priced if c.id in a.queues or not reads.get(c.id, set()).isdisjoint(a.sets))
             for q in catalogue.questions.values() for a in (*q.answers, *q.changes) if a.queues or not any_read.isdisjoint(a.sets)}
    return {key: cards for key, cards in found.items() if cards}


_MAY_START: Same[Mapping[tuple[OfferId, AnswerId], tuple[Card, ...]]] = Same()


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
