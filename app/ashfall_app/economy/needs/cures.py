"""The cards that end a need the page tells of."""
from ...design.cards import Card
from ...design.conditions import Atom, Condition, Fact, Join
from ...design.effects import StoreTarget
from ...design.evaluate import first
from ...design.opening.needs import Need
from ..stores import Town


def cures_shown(town: Town, card: Card) -> bool:
    return any(_shows(town, need) and _cures(town, need, card) for need in town.plan.catalogue.needs)


def _shows(town: Town, need: Need) -> bool:
    return need.told is not None and town.facts.holds(Atom(Fact.STATE, need.told.state)) and town.facts.holds(need.told.opens)


def _cures(town: Town, need: Need, card: Card) -> bool:
    """A need that shows at a low level is filled by the card, by what it gives, or by a rate that waits for it. One that shows at a high
    level is lowered by what the card takes."""
    assert need.told is not None
    level = town.plan.catalogue.levels.get(need.told.state)
    if level is not None and not level.at_most:
        return need.store in (first(card.inputs, town.facts.holds) or {})
    if need.store in card.brings or any(isinstance(t, StoreTarget) and t.store == need.store for effect, _ in card.pays for t in effect.reaches):
        return True
    fill = need.fill
    if fill is None or fill.rate is None:
        return fill is not None and fill.card == card.id
    return _asks_done(town.plan.catalogue.effects[fill.rate].when, card)


def _asks_done(when: Condition, card: Card) -> bool:
    if isinstance(when, Join):
        return any(_asks_done(part, card) for part in when.parts)
    return isinstance(when, Atom) and when.fact is Fact.DONE and when.name == card.id
