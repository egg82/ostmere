"""The work an open dilemma holds, read off the unlock set. Reads only. Semantics: design/offers/dilemma-holds.txt,
"DILEMMA HOLDS"."""
from ..core.derived import derived
from ..core.ids import CardId, OfferId
from ..core.rules import Rules
from ..core.state import Save
from ..orders.orders import AtLeast, Unlocked
from ..unlocks.unlocked import is_unlocked
from ..unlocks.unlocks import Unlock, UnlockKind


def _held_by(rules: Rules) -> dict[CardId, tuple[OfferId, ...]]:
    found: dict[CardId, tuple[OfferId, ...]] = {}
    for o in rules.offers:
        for card in o.holds:
            found[card] = (*found.get(card, ()), o.id)
    return found


def held_by(save: Save, rules: Rules, card: CardId) -> OfferId | None:
    """The first offer in rules order that holds `card` and is shown and not answered; None while no open offer holds it."""
    for offer in derived(rules, "_dilemma_holds", _held_by).get(card, ()):
        if (is_unlocked(save, rules, Unlock(UnlockKind.OFFER, offer))
                and not is_unlocked(save, rules, Unlock(UnlockKind.ANSWERED, offer))):
            return offer
    return None


def hold(save: Save, rules: Rules, card: CardId) -> AtLeast | None:
    """The answer `card` waits on: AtLeast(Unlocked(ANSWERED, o)) for the offer held_by names; None while none."""
    offer = held_by(save, rules, card)
    return None if offer is None else AtLeast(Unlocked(Unlock(UnlockKind.ANSWERED, offer)), 1, 1)
