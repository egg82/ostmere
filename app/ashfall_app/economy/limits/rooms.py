"""Whether a line that takes something has room for what it makes. One that would only waste what it takes gives up the hands. What a
hand-hour teaches or adds to the camp is no reason to go on."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.effects import PlaceTarget
from ...design.ids import PLAYER, PlaceId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import town_stores
from ..shares import Use, Worker
from ..stages import finished
from ..state import CardState, Day
from ..cardlife.piles import wanting
from ..stores import Town, amount_in, cap, line_use, uses
from .cellar import packed


FACES = {PlaceId("game:face"): (CardId("first_face"), CardId("sump"))}
"""The cards that each open one of what a crew's `per` counts. No field in the sheets says so."""


def has_room(town: Town, card: Card) -> bool:
    """For the line that has the hands any room will do, and another begins once there is room for a whole thing. What an open build
    wants always has room, and so has a line that takes nothing."""
    if (made := _made(town, card)) is None:
        return True
    begun = town.economy.days.get(PLAYER, Day(None)).tap == card.id
    wanted = {store for _, store in wanting(town)}
    return any(store in wanted or amount_in(town.economy, store) < (cap(town, store) if begun else _mark(town, store)) and not packed(town, store)
               for store in made)


def all_full(town: Town, card: Card) -> bool:
    """No store that the line fills has room for a whole thing, and no open build wants any of it: a round would be for nothing."""
    work, wanted = card.standing, {store for _, store in wanting(town)}

    def full(store: StoreId) -> bool:
        return store not in wanted and amount_in(town.economy, store) >= _mark(town, store)
    if work is None or not full(work.makes[0][0]):
        return False   # its first make alone answers for most, without working out what an hour of it does
    use = line_use(town, card, True)
    return use is not None and all(full(store) for store, _ in use.makes)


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


def room_now(town: Town, workers: tuple[Worker, ...]) -> Mapping[CardId, Fraction]:
    """The most hands there is a place for on a crew's card, for those that say so. The rest of their hands go on to the rest of the mix."""
    out: dict[CardId, Fraction] = {}
    for card in dict.fromkeys(c for worker in workers for plan in worker.plans for c in plan):
        doer = town.plan.catalogue.cards[card].doer
        if not isinstance(doer, ByParty) and doer.slots is not None:
            each = FACES[doer.per.place] if isinstance(doer.per, PlaceTarget) else ()
            opened = sum(finished(town.economy.cards.get(c, CardState()), town.plan.catalogue.cards[c]) for c in each) if each else 1
            out[card] = Fraction(doer.slots * opened)
    return out
