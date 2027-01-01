"""Whether a line that takes something has room for what it makes. One that would only waste what it takes gives up the hands. What a
hand-hour teaches or adds to the camp is no reason to go on."""
from collections.abc import Mapping, Set
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.effects import PlaceTarget
from ...design.ids import PLAYER, PlaceId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..loads.lying import by_load
from ..plan import town_stores
from ..shares import Use, Worker
from ..stages import finished, runs_by_tap
from ..state import CardState, Day
from ..cardlife.piles import wanting
from ..stores import Town, amount_in, cap, line_use, uses
from .cellar import packed


FACES = {PlaceId("game:face"): (CardId("first_face"), CardId("sump"))}
"""The cards that each open one of what a crew's `per` counts. No field in the sheets says so."""


RULED = "ruled:"
"""A tally for the line of a later stretch that a rule has the hands on. It has begun, so it goes on while there is any room and anything of
what it takes, where another waits for a whole thing of each."""
CROWDED = "crowded:"
"""A tally for a job that a rule on anybody's day but the player's asks for, or a rule on a mix that can do nothing else: from when it has no
room until there is some for a whole thing. The rule is passed over meanwhile."""


def has_room(town: Town, card: Card, piles: Set[StoreId] | None = None, begun: bool = False) -> bool:
    """For the line that has the hands any room will do, and another begins once there is room for a whole thing. What an open build
    wants always has room, and so has a line that takes nothing. An everyday job of a later stretch has room by the stores alone, whatever
    it takes, or by a build that has started (`laid_for`): the tile, the opened card, the refusal and the hands' letting go all ask here.
    `piles` are the stores whose spare goes to a pile, for who can't ask `laid_for` since that asks him. `begun`: somebody else's hands are
    on it, so any room will do."""
    if (made := _made(town, card)) is None:
        return True
    in_piles = made & piles if piles is not None else None
    if by_load(card):   # any room at all takes a load
        return any(amount_in(town.economy, store) < cap(town, store) and not packed(town, store) for store in made) or _in_a_pile(town, card, in_piles)
    if _any_room(town, card, made, begun):
        return True
    return _in_a_pile(town, card, in_piles) if runs_by_tap(card) else any(store in made for _, store in wanting(town))


def _in_a_pile(town: Town, card: Card, known: Set[StoreId] | None) -> bool:
    return laid_for(town, card) is not None if known is None else bool(known)


def laid_for(town: Town, card: Card) -> CardId | None:
    """The started build (SC81) whose pile gets what an everyday job of a later stretch makes, while its stores are full (863)."""
    if not (runs_by_tap(card) or by_load(card)) or (made := _made(town, card)) is None or _any_room(town, card, made):
        return None
    wants = wanting(town)
    return next((build for store in dict.fromkeys(s for _, s in wants if s in made) if (build := town.goes_to(town, wants, store))), None)


def _any_room(town: Town, card: Card, made: frozenset[StoreId], begun: bool = False) -> bool:
    on_it = begun or has_begun(town, card.id)
    return any(amount_in(town.economy, store) < (cap(town, store) if on_it else _mark(town, store)) and not packed(town, store) for store in made)


def has_begun(town: Town, card: CardId) -> bool:
    """A tap or a rule has all of the player's hands on the line."""
    return town.economy.days.get(PLAYER, Day(None)).tap == card or RULED + card in town.economy.tallies


def room_turns(town: Town, card: Card) -> list[tuple[StoreId, int]]:
    """What each store that the line makes crosses as there is room for a whole thing, as measures.Turn."""
    return [(store, _mark(town, store)) for store in _made(town, card) or ()]


def running_now(town: Town, workers: tuple[Worker, ...]) -> tuple[Use, ...]:
    """`uses`, in which the line that has all of the hands isn't slowed: it goes on while there is room, and then lets them go."""
    ruled = next((CardId(name.removeprefix(RULED)) for name in town.economy.tallies if name.startswith(RULED)), None)
    tap = town.economy.days.get(PLAYER, Day(None)).tap or ruled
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
    """What it is worked for, the needs that it meets among them. None for a line that takes nothing, or is closed, or `meets` a town's need.
    Of an everyday job of a later stretch, what it makes alone."""
    if card.standing and card.standing.meets:
        return None
    if by_load(card) and card.standing:   # with nothing lying on it, it has no line to ask
        return frozenset(store for store, _ in card.standing.makes)
    if runs_by_tap(card):
        use = line_use(town, card, True) if card.standing else None
        return None if use is None else frozenset(store for store, _ in use.makes)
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
