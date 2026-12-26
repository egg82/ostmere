"""The jobs that name one person who isn't the player, by name or by a state (704). One with an end comes first in that person's
day until it is done, whatever their mix or their crew's says, while it can run. One that goes round for ever takes an equal part
with no mix set.

A rate on the hours of a crew that has no card of its own names no job either, so its jobs are written here (`sent`)."""
from collections.abc import Mapping

from ...design.cards import Again, ByParty, Card
from ...design.ids import PLAYER, CrewId, EffectId, PersonId
from ...engine.core.ids import CardId
from ..stores import Town, acts

SENT: Mapping[EffectId, tuple[CrewId, tuple[CardId, ...]]] = {
    EffectId("i-5/r_field"): (CrewId("field"), tuple(map(CardId, (
        "dig_roots", "bed_stones", "more_beds", "beds_all", "beds_six", "beds_half", "beds_two", "beds_rest")))),
    EffectId("i-5/r_road"): (CrewId("road"), tuple(map(CardId, (
        "road_start", "road_robert", "road_mine", "road_end_robert", "road_end_mine", "road_bridge")))),
}
"""By rate: the crew, and the jobs that its hours are on while the rate holds. No field in the sheets says which cards are the beds,
the root ground or the road."""


def sent(town: Town, crew: CrewId, open_: tuple[CardId, ...]) -> tuple[CardId, ...]:
    """Those of `open_` that a rate has the crew on. A mix set for the crew stands in their place."""
    rates = town.plan.catalogue.effects
    return tuple(card for name, (whose, cards) in SENT.items() if whose == crew and name in rates and acts(town, rates[name])
                 for card in cards if card in open_)


def firsts(town: Town, who: PersonId, own: tuple[CardId, ...]) -> tuple[CardId, ...]:
    """Of the cards that name `who`, those that come first in their day."""
    return tuple(card for card in _alone(town, who, own) if _ends(town.plan.catalogue.cards[card]))


def rounds(town: Town, who: PersonId, own: tuple[CardId, ...]) -> tuple[CardId, ...]:
    """Those that never do."""
    return tuple(card for card in _alone(town, who, own) if not _ends(town.plan.catalogue.cards[card]))


def _alone(town: Town, who: PersonId, own: tuple[CardId, ...]) -> tuple[CardId, ...]:
    """Those that nobody else is on."""
    if who == PLAYER:
        return ()
    cards = town.plan.catalogue.cards
    return tuple(card for card in own if not isinstance(doer := cards[card].doer, ByParty)
                 and not any(town.facts.holds(m.when) for m in doer.along))


def _ends(card: Card) -> bool:
    return card.stages is not None and card.again in (None, Again.TAP)
