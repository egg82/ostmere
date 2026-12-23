"""When a card of the opening that can't be tapped yet could be, as things go now. A card's "When ready" is offered on it (SC22)."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.cards import Card
from ...design.ids import PLAYER
from ...economy.cards import Wait, asks, state_of, waits
from ...economy.limits.floors import floor, spare
from ...economy.settling.spans import reaches
from ...economy.stages import under_way
from ...economy.state import Day, StoreLevel
from ...engine.core.ids import CardId, StoreId
from ..work import Queueing, queues_as
from .desk import Desk
from .picked import lacks


def opens_at(d: Desk, card: Card, ready: Mapping[CardId, int]) -> int | None:
    """None too for a line of the mix, for one that can be tapped now or is under way, and where nobody can say."""
    town = d.at.town
    if queues_as(card, d.facts) is not Queueing.TAP or under_way(state_of(town.economy, card.id)):
        return None
    lacking, others = lacks(town, card), set(waits(town, card)) - {Wait.TAP}
    if lacking is None or others - {Wait.PILE}:
        return None
    if not others:
        return ready.get(lacking.card) if lacking.card else None
    pile = state_of(town.economy, card.id).pile
    times = [_there(d, store, n - pile.get(store, 0)) for store, n in asks(town, card, None).items() if n - pile.get(store, 0) > spare(town, store)]
    known = [t for t in times if t is not None]
    return max(known) if known and len(known) == len(times) else None


def _there(d: Desk, store: StoreId, takes: int) -> int | None:
    """When the store can pay that. None: it doesn't rise, has no room for it, or a rule that is on lets go of it before then."""
    town, cap = d.at.town, d.at.caps.get(store)
    need = takes + floor(town, store)
    if cap is not None and need > cap:
        return None
    day = town.economy.days.get(PLAYER, Day(None))
    on = [rule.when for i, rule in enumerate(day.rules) if i in day.on]
    if any(isinstance(w, StoreLevel) and w.store == store and not w.over and w.until < need for w in on):
        return None
    return reaches(d.at.table.rates.get(store, Fraction(0)), d.save.economy.time, takes - spare(town, store))
