"""Whose hands could be on a card, whoever is on it now."""
from fractions import Fraction

from ...design.ids import PLAYER, CrewId, PersonId
from ...engine.core.ids import CardId
from ..cardlife.hurts import off_work
from ..cards import all_day
from ..hands.pace import fit
from ..hands.people import folk_of
from ..shares import NONE, WHOLE
from ..stores import Town


def could_work(town: Town, who: PersonId) -> frozenset[CardId]:
    """The cards that `who` could have hands on now, waiting for nothing else: they are here and fit, and nothing has their whole day."""
    folk = folk_of(town)
    taken = who in folk.away or who == PLAYER and all_day(town) or sum((p.of_day for p in folk.claims_of(who)), NONE) >= WHOLE
    if taken or not fit(town, who):
        return frozenset()
    return frozenset((*folk.for_all, *folk.own(who))) - off_work(town, who) - folk.cant_of(who)


def hour_on(town: Town, card: CardId) -> Fraction:
    """The hand-hours in an hour of the player's with nothing else to do, or of the first who could where the player can't work the card."""
    folk = folk_of(town)
    could = (who for who in folk.here if card in {*folk.for_all, *folk.own(who), *(c.id for c in folk.for_crew.get(folk.crew_of.get(who, CrewId("")), ()))} - off_work(town, who) - folk.cant_of(who))
    return next((n for who in could if (n := fit(town, who) * folk.quick(who, town.plan.catalogue.cards[card]))), WHOLE)
