"""How many a card takes, where a rate changes it (ii-7/r_way_alone, ii-7/r_way_party_more). The party, the picker and the
odds all go by this number."""
from ...design.cards import ByParty, Card
from ...design.effects import CardTarget, Do, Effect, Measured, On, Per, StateTarget
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId
from ..stores import Town, acts


def seats(effect: Effect) -> bool:
    """A rate on the people of party cards, within a state's pick: it sets those beside the player, or adds to the places."""
    within = bool(effect.within) and all(isinstance(t, StateTarget) for t in effect.within)
    cards = all(isinstance(t, CardTarget) for t in effect.reaches)
    return effect.on is On.CAP and effect.unit == "people" and effect.per in (Per.STANDING, Per.EACH) and within and cards


def places_of(town: Town, card: Card) -> int:
    """The card's places now."""
    doer = card.doer
    assert isinstance(doer, ByParty)
    places = first(doer.slots, town.facts.holds) or 0
    for effect in sorted(_acting(town, card), key=lambda e: e.op is not Do.SET):
        by = int(effect.amount) if not isinstance(effect.amount, Measured) else 0
        if effect.op is Do.SET:
            places = by + (PLAYER in doer.come)
        else:
            places += by if effect.op is Do.ADD else -by
    return max(0, places)


def barred(town: Town, card: Card, person: PersonId) -> bool:
    """A rate leaves no place beside the player, and this is somebody else."""
    none = any(e.op is Do.SET and e.amount == 0 for e in _acting(town, card))
    return person != PLAYER and none


def _acting(town: Town, card: Card) -> list[Effect]:
    at = CardTarget(card.id)
    return [e for e in town.plan.catalogue.effects.values() if seats(e) and at in e.reaches and acts(town, e)]
