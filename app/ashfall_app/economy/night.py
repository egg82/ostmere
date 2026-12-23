"""What a night took and gave, in one piece at the dawn that ends it: the amounts written by the night, and what spoiled."""
from collections.abc import Callable
from dataclasses import dataclass, replace
from fractions import Fraction

from ..design.effects import Effect, StoreTarget
from ..engine.core.ids import StoreId
from ..engine.core.units import QUANTITY_SCALE
from .changes import held, shift
from .shares import NONE, Source, fed
from .state import Economy
from .stores import Town, acts, amount_in, amounts, how_held


@dataclass(frozen=True)
class Dawned:
    """The town as the night's own amounts leave it, for whoever adds something to a dawn."""

    town: Town
    turn: bool
    bill: bool
    visited: bool
    seed: int


def mixed(dawned: Dawned) -> Economy:
    """Claims by the day, and what comes to rest (item E3)."""
    return dawned.town.economy


def healed(dawned: Dawned) -> Economy:
    """Hurts, beds and the sick (item E5)."""
    return dawned.town.economy


def printed(dawned: Dawned) -> Economy:
    """What the lines count by the day (item E9)."""
    return dawned.town.economy


def billed(dawned: Dawned) -> Economy:
    """The season's bill and what a turn brings (item E10). It will want to hand back `Step.sets` too."""
    return dawned.town.economy


def raided(dawned: Dawned) -> Economy:
    """Raids, guards and what is on the road (item S1)."""
    return dawned.town.economy


SEAMS: tuple[Callable[[Dawned], Economy], ...] = (mixed, healed, printed, billed, raided)


def passed(dawned: Dawned) -> Economy:
    """The night's amounts, then what spoils of what is left, then each item's own."""
    town = _spoiled(_nightly(dawned.town))
    for seam in SEAMS:
        town = replace(town, economy=seam(replace(dawned, town=town)))
    return town.economy


def _nightly(town: Town) -> Town:
    """What came in is there for what the night wants, and those that want the same store share it as by day (EN57)."""
    gives: dict[StoreId, Fraction] = {}
    wants: dict[StoreId, dict[Source, Fraction]] = {}
    for effect in town.plan.nightly:
        for store, n in amounts(town, effect) if acts(town, effect) else ():
            if n > 0:
                gives[store] = gives.get(store, NONE) + n
            elif n < 0:
                wants.setdefault(store, {})[effect.id] = -n
    for store in sorted(gives.keys() | wants.keys()):
        there = Fraction(amount_in(town.economy, store), QUANTITY_SCALE) + gives.get(store, NONE)
        how = how_held(town, {}, {store: 0})[store]
        taken = sum(fed(there, wants.get(store, {}), how).values(), NONE)
        town = _by(town, store, int((gives.get(store, NONE) - taken) * QUANTITY_SCALE))
    return town


def _by(town: Town, store: StoreId, by: int) -> Town:
    room = held(town, store).room
    return replace(town, economy=shift(town, store, by if room is None else min(by, room)))


def _spoiled(town: Town) -> Town:
    parts: dict[StoreId, Fraction] = {}
    for effect in town.plan.spoiling:
        for store in _reached(effect) if acts(town, effect) else ():
            assert isinstance(effect.amount, Fraction)
            parts[store] = max(parts.get(store, NONE), effect.amount)
    for store, part in sorted(parts.items()):
        town = _by(town, store, -int(amount_in(town.economy, store) * part))
    return town


def _reached(effect: Effect) -> tuple[StoreId, ...]:
    return tuple(t.store for t in effect.reaches if isinstance(t, StoreTarget))
