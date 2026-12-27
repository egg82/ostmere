"""The jobs that name one person who isn't the player, by name or by a state (704). One with an end comes first in that person's
day until it is done, whatever their mix or their crew's says, while it can run. One that goes round for ever takes an equal part
with no mix set. Where one with an end that nobody else can do waits for a store alone, they make that store first."""
from collections.abc import Callable, Iterable

from ...design.cards import Again, ByParty, Card
from ...design.effects import PersonTarget, StateTarget, Who
from ...design.ids import PLAYER, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cards import Wait, lacking, waits
from ..stores import Town

_TAKING = Same[tuple[Card, ...]](keeps=2)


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


def makers(town: Town, who: PersonId, named: Callable[[Who], bool], could: Iterable[CardId]) -> tuple[CardId, ...]:
    """Of the lines that `who` `could` work, those that make what a job of theirs alone waits for. `named` says whether a `crew` is them."""
    cards = town.plan.catalogue.cards
    taking = _TAKING.of(town.plan.catalogue, lambda: tuple(card for card in cards.values() if _takes_for_one(card)))
    short = {store for card in taking if _only(town, card, who, named) and waits(town, card) == (Wait.PILE,) for store in lacking(town, card)}
    return tuple(card for card in could if (line := cards[card].standing) and any(store in short for store, _ in line.makes)) if short else ()


def _takes_for_one(card: Card) -> bool:
    """The part that no town changes: a job with an end that takes from the stores and could be one person's own."""
    doer = card.doer
    one = len(doer.come) == 1 and not doer.along if isinstance(doer, ByParty) else isinstance(doer.crew, PersonTarget | StateTarget)
    return one and card.stages is not None and card.standing is None and any(case.value for case in card.inputs)


def _only(town: Town, card: Card, who: PersonId, named: Callable[[Who], bool]) -> bool:
    doer = card.doer
    if isinstance(doer, ByParty):
        return doer.come == (who,)
    return doer.crew is not None and named(doer.crew) and not any(town.facts.holds(m.when) for m in doer.along)


def _ends(card: Card) -> bool:
    return card.stages is not None and card.again in (None, Again.TAP)
