"""What a mix that nobody has set does by itself for the town's needs (SC41; format.md, "Standing cards"): a tired town's rest is one of its
jobs, and while the town is hungry the hands left after that get food in before anything else."""
import math
from collections.abc import Iterable, Iterator, Mapping, Set
from dataclasses import replace
from fractions import Fraction
from itertools import chain

from ...design.cards import Standing
from ...design.parts.town_needs import StoreEmpty
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..hands.claims import after_claims
from ..shares import NONE, WHOLE, Part, alike, without
from ..stores import MEALS, Town, amount_in, cap, is_out, mouths
from .town import felt, on

type Plans = tuple[Mapping[CardId, Fraction], ...]
LACKS = "meal_lacks:"
"""A tally for each store that the next meal lacks something of: from when it runs out, until the pot can draw on it again and it
has enough for each who eats from the pot (as limits/pot.py counts a meal), or is full."""


def rests(town: Town, cards: Iterable[CardId]) -> tuple[CardId, ...]:
    """Those of `cards` that meet a need the town has now."""
    now = felt(town)
    return tuple(card for card in cards if (work := town.plan.catalogue.cards[card].standing) and work.meets and work.meets.need in now)


def food_first(town: Town, cards: tuple[CardId, ...]) -> Plans:
    """What those of `cards` that get food in are shared out as: first to what the next meal lacks, then to the food itself."""
    return tuple(plan for makers in _in_turn(town, cards) for plan in alike(makers))


def helping(town: Town, cards: tuple[CardId, ...], full: Set[StoreId]) -> tuple[CardId, ...]:
    """Those of a need's `cards` that help now, in the same order: not one whose own store is full."""
    can = tuple(card for card in cards if not ((work := town.plan.catalogue.cards[card].standing) and _makes(work) in full))
    return tuple(dict.fromkeys((*chain.from_iterable(_in_turn(town, can)), *can)))


def _in_turn(town: Town, cards: tuple[CardId, ...]) -> tuple[tuple[CardId, ...], ...]:
    """Those that make what the next meal lacks, then those that make the food itself."""
    if not (foods := _short_of(town)):
        return ()
    lacks = {StoreId(name.removeprefix(LACKS)) for name in town.economy.tallies if name.startswith(LACKS)}
    return _makers(town, cards, lacks), _makers(town, cards, foods)


def parted(rest: Mapping[CardId, Fraction], day: Plans, claims: tuple[Part, ...], in_order: bool) -> Iterator[tuple[Fraction, Plans, tuple[Part, ...]]]:
    """Somebody's time in at most two parts, each with what it goes to: `rest` stands apart, so what the other jobs can't use never adds to it."""
    share = sum(rest.values(), NONE)
    gone = share * max(NONE, WHOLE - sum((p.of_day for p in claims), NONE))
    if gone:
        day, claims = without(day, rest.keys()), tuple(replace(p, of_day=p.of_day / (1 - gone)) for p in claims)
    yield WHOLE - gone, after_claims(day, claims, in_order) if claims else day, claims
    if gone:
        yield gone, ({card: n / share for card, n in rest.items()},), ()


def lacking(town: Town) -> dict[str, int]:
    """The tallies from here on, each with the amount that ends it. They change only as a store runs out or its draws start again, and at that amount."""
    out: dict[str, int] = {}
    for store, enough in _next_meal(town).items() if MEALS in _short_of(town) else ():
        if is_out(town, store) or LACKS + store in town.economy.tallies and amount_in(town.economy, store) < enough:
            out[LACKS + store] = enough
    return out


def turns(town: Town) -> list[tuple[StoreId, int]]:
    """As measures.Turn."""
    return [(StoreId(name.removeprefix(LACKS)), enough) for name, enough in town.economy.tallies.items() if name.startswith(LACKS)]


def _short_of(town: Town) -> set[StoreId]:
    """The stores whose being empty makes the town hungry now."""
    return {entry.brought.store for _, entry in on(town) if isinstance(entry.brought, StoreEmpty)}


def _next_meal(town: Town) -> dict[StoreId, int]:
    out: dict[StoreId, int] = {}
    for card in town.plan.standing:
        if (work := card.standing) and _makes(work) == MEALS and town.facts.holds(card.when):
            for store, n in work.takes:
                out[store] = max(out.get(store, 0), min(cap(town, store), math.ceil(n * mouths(town) * QUANTITY_SCALE)))
    return out


def _makes(work: Standing) -> StoreId | None:
    return work.makes[0][0] if work.makes else None


def _makers(town: Town, cards: tuple[CardId, ...], stores: set[StoreId]) -> tuple[CardId, ...]:
    return tuple(card for card in dict.fromkeys(cards) if (work := town.plan.catalogue.cards[card].standing) and _makes(work) in stores)
