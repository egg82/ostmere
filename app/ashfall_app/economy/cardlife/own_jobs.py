"""The jobs that name one person who isn't the player, by name or by a state (704). One with an end comes first in that person's
day until it is done, whatever their mix or their crew's says, while it can run. One that goes round for ever takes an equal part
with no mix set."""
from ...design.cards import Again, ByParty, Card
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId
from ..stores import Town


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
