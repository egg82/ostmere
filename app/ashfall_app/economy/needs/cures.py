"""Which needs hold, and the cards that end each: the opening's until the hand-over, the town's from then on."""
from collections.abc import Callable, Iterable

from ...design.cards import Card
from ...design.compile.heaps import on_heap
from ...design.conditions import Atom, Condition, Fact, Join
from ...design.effects import Do, Effect, On, StoreTarget
from ...design.evaluate import first
from ...design.ids import StateId
from ...design.opening.needs import Need
from ...design.parts.town_needs import TownNeed
from ...engine.core.ids import CardId, StoreId
from ..stores import Town
from .town import felt, handed


def cures_shown(town: Town, card: Card) -> bool:
    return any(town.facts.holds(Atom(Fact.STATE, state)) and cures(town, need, card) for state, need in opened(town))


def opened(town: Town) -> tuple[tuple[StateId, Need | TownNeed], ...]:
    """The needs that the page may tell of by now, felt at this moment or not, each by its state."""
    if handed(town):
        return tuple((StateId(need.id), need) for need in town.plan.catalogue.town_needs)
    return tuple((need.told.state, need) for need in town.plan.catalogue.needs if need.told and town.facts.holds(need.told.opens))


def curing(town: Town, need: Need | TownNeed, cards: Iterable[Card]) -> tuple[CardId, ...]:
    """Those of the cards that end it, a town's need's in the order its sheet lists them."""
    found = tuple(card.id for card in cards if cures(town, need, card))
    return tuple(sorted(found, key=need.met_by.index)) if isinstance(need, TownNeed) else found


def unfelt(town: Town, card: Card) -> StateId | None:
    """The state of the first need that the card meets and nobody has. None where somebody has one that it meets."""
    met = [state for state, need in opened(town) if cures(town, need, card)]
    return None if any(town.facts.holds(Atom(Fact.STATE, state)) for state in met) else next(iter(met), None)


def idle_need(town: Town, card: Card) -> StateId | None:
    """Of a job that gives nothing but what fills needs, while nobody can have any of them: the state of the first. What an hour of
    hands on it adds (`per: hand_hour`) is no gain of the job.

    A job that `meets` a town's need is one while the town doesn't have it."""
    if card.standing and card.standing.meets:
        met = StateId(card.standing.meets.need)
        return None if met in felt(town) else met
    if (card.stages is not None or card.standing or card.brings or card.marks or card.outcomes or card.settings or card.pays
            or card.practice_hh or any(case.value for case in card.skill)):
        return None
    rates = town.plan.with_card.get(card.id, ())
    if any(e.on is not On.STORE or e.op is not Do.ADD for e in rates):
        return None
    made = {t.store if isinstance(t, StoreTarget) else None for e in rates for t in e.reaches}
    filled = [n for n in town.plan.catalogue.needs if n.store in made or n.fill and n.fill.card == card.id]
    if made - {n.store for n in filled} or any(n.told is None or town.facts.holds(n.told.opens) for n in filled):
        return None
    return next((n.told.state for n in filled if n.told), None)


def cures(town: Town, need: Need | TownNeed, card: Card) -> bool:
    """A town's need is ended by the cards its sheet lists. Of the opening's, a need that shows at a low level is filled by the card, by what it gives, or by a rate that waits for it or burns what the card
    gives: one step, so what only makes the input of that card cures nothing. One that shows at a high level is lowered by what the
    card takes."""
    if isinstance(need, TownNeed):
        return card.id in need.met_by
    assert need.told is not None
    level = town.plan.catalogue.levels.get(need.told.state)
    if level is not None and not level.at_most:
        return need.store in (first(card.inputs, town.facts.holds) or {})
    fires = (e for e in town.plan.with_card.get(card.id, ()) if e.on is On.STORE and e.op is Do.ADD and town.facts.holds(e.when))
    if need.store in card.brings or any(_into(effect, need.store) for effect in (*(e for e, _ in card.pays), *fires)):
        return True
    fill = need.fill
    if fill is None or fill.rate is None:
        return fill is not None and fill.card == card.id
    rate = town.plan.catalogue.effects[fill.rate]
    return _asks_done(rate.when, card) or gives_burned(card, rate, town.facts.holds)


def gives_burned(card: Card, rate: Effect, holds: Callable[[Condition], bool]) -> bool:
    return rate.on is On.NEED and any(isinstance(t, StoreTarget) and gives(card, t.store, holds) for t in rate.reaches)


def gives(card: Card, store: StoreId, holds: Callable[[Condition], bool], done: int = 0) -> bool:
    """What the card says it gives: at once, as a line of work, or by what it pays now. `done` stages of it are paid."""
    return (store in card.brings or card.standing is not None and any(s == store for s, _ in card.standing.makes)
            or any(_into(pay, store) for pay, stage in card.pays if (stage is None or stage > done) and holds(pay.when)))


def _into(effect: Effect, store: StoreId) -> bool:
    """By where the scope has it go: what goes into a place's own store is no gain of the town's."""
    return any(isinstance(t, StoreTarget) and t.store == store for t in on_heap(effect, ()).reaches)


def _asks_done(when: Condition, card: Card) -> bool:
    if isinstance(when, Join):
        return any(_asks_done(part, card) for part in when.parts)
    return isinstance(when, Atom) and when.fact is Fact.DONE and when.name == card.id
