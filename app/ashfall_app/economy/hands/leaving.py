"""What the player owes in hours as a card's party sets out: for that card's own trips, or for each walk somebody would have gone on."""
from collections.abc import Iterable, Mapping

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, Effect, Event
from ...design.ids import PLAYER, PersonId, StateId
from ...engine.core.ids import CardId
from ..state import Trip
from .hours import owed_each, takes_each

IN_PLACE_OF: Mapping[str, StateId] = {"game:walk": StateId("stayer")}
"""By what a rate is `for`, the state that names whose place the player takes. The sheets have no field for it."""


def owed_by_card(catalogue: Catalogue, brought: Iterable[Effect]) -> Mapping[CardId, tuple[Effect, ...]]:
    """A walk is a trip on a card whose people are picked, with hours out (489)."""
    walks = tuple(c.id for c in catalogue.cards.values() if isinstance(c.doer, ByParty) and c.hours_out)
    out: dict[CardId, tuple[Effect, ...]] = {}
    for effect in brought:
        own = tuple(t.card for t in effect.each if isinstance(t, CardTarget)) if owed_each(effect) else ()
        for card in walks if in_place_of(effect) and takes_each(effect) else own:
            out[card] = (*out.get(card, ()), effect)
    return out


def in_place_of(effect: Effect) -> StateId | None:
    return next((IN_PLACE_OF[t.name] for t in effect.each if isinstance(t, Event) and t.name in IN_PLACE_OF), None)


def owed_by(effect: Effect, card: Card, trip: Trip, stayer: object) -> bool:
    """`stayer` is what the state of `in_place_of` says. A walk the player is on, or that the stayer has no place on, owes nothing."""
    if in_place_of(effect) is None:
        return True
    could = card.doer.come if isinstance(card.doer, ByParty) else ()
    return isinstance(stayer, str) and PersonId(stayer) in could and PLAYER not in (*trip.people, *trip.along)
