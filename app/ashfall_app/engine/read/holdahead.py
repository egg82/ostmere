"""A tap's drawn landing, dropped when a dilemma will hold its card first (design/offers/dilemma-holds.txt, "DILEMMA
HOLDS", drawn landings). Reads only."""
from ..core.derived import derived
from ..core.events import EventKind
from ..core.ids import CardId, OfferId
from ..core.rules import Rules
from ..core.state import Save
from ..loop.schedule import events
from ..unlocks.unlocks import UnlockKind


def _showing(rules: Rules) -> dict[CardId, frozenset[str]]:
    """Each held card's triggers that show an offer holding it."""
    shows: dict[OfferId, frozenset[str]] = {}
    for t in rules.triggers:
        for u in t.outcome.unlocks:
            if u.kind is UnlockKind.OFFER:
                shows[OfferId(u.id)] = shows.get(OfferId(u.id), frozenset()) | {str(t.id)}
    found: dict[CardId, frozenset[str]] = {}
    for o in rules.offers:
        for card in o.holds:
            found[card] = found.get(card, frozenset()) | shows.get(o.id, frozenset())
    return found


def landing(save: Save, rules: Rules, card: CardId, at: int | None) -> int | None:
    """`at`, a tap's drawn landing, or None when a trigger showing an offer that holds `card` is due at or before it
    under the current segments: the hold would stop the tap there, so the landing would not come true by itself."""
    if at is None:
        return None
    triggers = derived(rules, "_hold_showing", _showing).get(card, frozenset())
    if not triggers:
        return at
    due = any(e.kind is EventKind.TRIGGER and e.subject in triggers and e.time <= at for e in events(save, rules))
    return None if due else at
