"""A rate that can move only so much in all (format.md, "Rates")."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.ids import EffectId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import Plan
from ..shares import Source

POOLED = "pool:"
"""A tally by rate: what it has moved of its `pool`."""


def pool_left(plan: Plan, tallies: Mapping[str, int], source: Source) -> int | None:
    """What a rate with a `pool` can still move, in engine units. None for one without."""
    if (effect := plan.pooled.get(EffectId(source))) is None:
        return None
    assert effect.pool is not None
    most = plan.catalogue.effects[effect.pool].amount
    assert isinstance(most, Fraction)
    return max(0, int(most * QUANTITY_SCALE) - tallies.get(POOLED + source, 0))
