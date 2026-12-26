"""What is counted as it moves: a rate that can move only so much in all, what has been taken from a pool that cards draw down
(EN112), and what a standing card makes of something that it counts down (format.md, "Rates" and `thins`)."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, Do, Effect, On, Per
from ...design.ids import EffectId, StateId
from ...design.parts.kept import Holder
from ...design.sum_index import item_key
from ...engine.core.ids import CardId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import Plan
from ..settling.spans import moved
from ..shares import Line, Source
from ..state import CardState, Economy

POOLED = "pool:"
"""A tally by rate: what it has moved of its `pool`, or what the cards of a pool have taken out of it."""
MADE = "made:"
"""A tally by standing card with `thins`: what it has made of the first thing it makes."""


def pool_left(plan: Plan, tallies: Mapping[str, int], source: Source) -> int | None:
    """What a rate with a `pool` can still move, in engine units. None for one without."""
    if (effect := plan.pooled.get(EffectId(source))) is None:
        return None
    assert effect.pool is not None
    most = plan.catalogue.effects[effect.pool].amount
    assert isinstance(most, Fraction)
    return max(0, int(most * QUANTITY_SCALE) - tallies.get(POOLED + source, 0))


def pools(catalogue: Catalogue) -> tuple[Effect, ...]:
    """What stands somewhere at so many at most, and the cards it is `within` draw it down."""
    return tuple(e for e in catalogue.effects.values() if e.on is On.CAP and e.held_in is Holder.POOL)


def of_pools(catalogue: Catalogue) -> tuple[Effect, ...]:
    """The pools, and what gives each back as a season turns."""
    held = pools(catalogue)
    back = (e for e in catalogue.effects.values() if e.on is On.STORE and e.op is Do.TIMES and e.per is Per.SEASON
            and any((e.of, e.within) == (pool.of, pool.within) for pool in held))
    return (*held, *back)


def drawn_from(catalogue: Catalogue, pay: EffectId) -> Effect | None:
    """The pool that a card's pay comes out of."""
    return next((pool for pool in pools(catalogue) for card in pool.within if isinstance(card, CardTarget)
                 for effect, _ in catalogue.cards[card.card].pays if effect.id == pay and effect.of == pool.of), None)


def stands(pool: Effect, tallies: Mapping[str, int]) -> int:
    """What is left in a pool, in engine units. One that nothing has been taken from is full."""
    assert isinstance(pool.amount, Fraction)
    return max(0, int(pool.amount * QUANTITY_SCALE) - tallies.get(POOLED + pool.id, 0))


def open_to(pool: Effect, pay: Effect, tallies: Mapping[str, int]) -> int:
    """What a card's pay may still take: what stands in the pool over what that pay `leaves`."""
    return max(0, stands(pool, tallies) - int((pay.leaves or 0) * QUANTITY_SCALE))


def out_of_reach(catalogue: Catalogue, card: Card, economy: Economy) -> bool:
    """Its pool holds no more than its pay leaves, however many stages are done. A party that is out on it comes home first."""
    return economy.cards.get(card.id, CardState()).trip is None and nothing_over(catalogue, card, economy.tallies)


def nothing_over(catalogue: Catalogue, card: Card, tallies: Mapping[str, int]) -> bool:
    """A pay of the card that leaves so many in its pool finds no more than that there."""
    return any((pool := drawn_from(catalogue, pay.id)) is not None and not open_to(pool, pay, tallies)
               for pay, _ in card.pays if pay.leaves is not None)


def tallied(plan: Plan, tallies: Mapping[str, int], lines: tuple[Line, ...], since: int, to: int) -> dict[str, int]:
    """The tallies once these lines have run from `since` to `to`. What a full store has no room for isn't moved, nor made."""
    out = dict(tallies)
    for line in lines:
        if line.gets <= 0:
            continue
        if left := pool_left(plan, tallies, line.source):
            out[POOLED + line.source] = out.get(POOLED + line.source, 0) + min(left, moved(line.gets, since, to))
        card = plan.catalogue.cards.get(CardId(line.source))
        if card and card.standing and card.standing.thins and line.store == card.standing.makes[0][0]:
            out[MADE + card.id] = out.get(MADE + card.id, 0) + moved(line.gets, since, to)
    return out


def left_standing(plan: Plan, tallies: Mapping[str, int], what: StateId) -> int | None:
    """How many are left of something that standing cards count down, never below none. None where nothing says how many there were."""
    began = [e.amount for e in plan.catalogue.effects.values() if e.op is Do.SET and item_key(e.of) == what and isinstance(e.amount, Fraction)]
    if not began:
        return None
    gone = sum(tallies.get(MADE + card.id, 0) // (each * QUANTITY_SCALE)
               for card in plan.standing if card.standing for name, each in card.standing.thins if name == what)
    return max(0, int(sum(began)) - gone)
