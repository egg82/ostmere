"""Whether a line that takes something has room for what it makes. One that would only waste what it takes gives up the hands. What a
hand-hour teaches or adds to the camp is no reason to go on."""
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import town_stores
from ..shares import Use, Worker
from ..state import Day
from ..stores import Town, amount_in, cap, line_use, uses, wanting
from .cellar import packed


def has_room(town: Town, card: Card) -> bool:
    """For the line that has the hands any room will do, and another begins once there is room for a whole thing. What an open build
    wants always has room, and so has a line that takes nothing."""
    if (made := _made(town, card)) is None:
        return True
    begun = town.economy.days.get(PLAYER, Day(None)).tap == card.id
    wanted = {store for _, store in wanting(town)}
    return any(store in wanted or amount_in(town.economy, store) < (cap(town, store) if begun else _mark(town, store)) and not packed(town, store)
               for store in made)


def room_turns(town: Town, card: Card) -> list[tuple[StoreId, int]]:
    """What each store that the line makes crosses as there is room for a whole thing, as measures.Turn."""
    return [(store, _mark(town, store)) for store in _made(town, card) or ()]


def running_now(town: Town, workers: tuple[Worker, ...]) -> tuple[Use, ...]:
    """`uses`, in which the line that has all of the hands isn't slowed: it goes on while there is room, and then lets them go."""
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    card = None if tap is None else town.plan.catalogue.cards[tap]
    running = uses(town, workers)
    if card is None or not card.standing or not has_room(town, card):
        return running
    return tuple(replace(use, wastes=True) if use.source == card.id else use for use in running)


def _mark(town: Town, store: StoreId) -> int:
    """The least that leaves no room for a whole thing. A store too small for one has room while it is empty."""
    top = cap(town, store)
    return min(top, max(0, top - QUANTITY_SCALE) + 1)


def _made(town: Town, card: Card) -> frozenset[StoreId] | None:
    """What it is worked for, the needs that it meets among them. None for a line that takes nothing, or is closed."""
    use = line_use(town, card, True)
    if use is None or not use.takes:
        return None
    needs = {need.store: need.fill for need in town.plan.catalogue.needs}
    by_hand = {store for effect in town.plan.catalogue.by_hand.get(card.id, ()) for store in town_stores(effect)}
    filled = {store for store, fill in needs.items() if store in by_hand or fill and fill.card == card.id}
    return frozenset(store for store, _ in use.makes) | filled
