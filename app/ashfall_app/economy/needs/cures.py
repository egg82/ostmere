"""The cards that end a need the page tells of."""
from ...design.cards import Card
from ...design.conditions import Atom, Condition, Fact, Join
from ...design.effects import Do, Effect, On, StoreTarget
from ...design.evaluate import first
from ...design.opening.needs import Need, NeedTold
from ..stores import Town


def cures_shown(town: Town, card: Card) -> bool:
    return any(town.facts.holds(Atom(Fact.STATE, told.state)) and cures(town, need, card) for need, told in opened(town))


def opened(town: Town) -> tuple[tuple[Need, NeedTold], ...]:
    """The needs that the page may tell of by now, felt at this moment or not."""
    return tuple((need, need.told) for need in town.plan.catalogue.needs if need.told and town.facts.holds(need.told.opens))


def cures(town: Town, need: Need, card: Card) -> bool:
    """A need that shows at a low level is filled by the card, by what it gives, or by a rate that waits for it. One that shows at a high
    level is lowered by what the card takes."""
    assert need.told is not None
    level = town.plan.catalogue.levels.get(need.told.state)
    if level is not None and not level.at_most:
        return need.store in (first(card.inputs, town.facts.holds) or {})
    fires = (e for e in town.plan.with_card.get(card.id, ()) if e.on is On.STORE and e.op is Do.ADD and town.facts.holds(e.when))
    if need.store in card.brings or any(_reaches(effect, need) for effect in (*(e for e, _ in card.pays), *fires)):
        return True
    fill = need.fill
    if fill is None or fill.rate is None:
        return fill is not None and fill.card == card.id
    return _asks_done(town.plan.catalogue.effects[fill.rate].when, card)


def _reaches(effect: Effect, need: Need) -> bool:
    return any(isinstance(t, StoreTarget) and t.store == need.store for t in effect.reaches)


def _asks_done(when: Condition, card: Card) -> bool:
    if isinstance(when, Join):
        return any(_asks_done(part, card) for part in when.parts)
    return isinstance(when, Atom) and when.fact is Fact.DONE and when.name == card.id
