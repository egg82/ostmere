"""What is counted as it moves: a rate that can move only so much in all, and what a standing card makes of something that it counts
down (format.md, "Rates" and `thins`)."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.effects import Do
from ...design.ids import EffectId, StateId
from ...design.sum_index import item_key
from ...engine.core.ids import CardId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import Plan
from ..settling.spans import moved
from ..shares import Line, Source

POOLED = "pool:"
"""A tally by rate: what it has moved of its `pool`."""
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
