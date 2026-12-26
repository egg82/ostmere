"""The old oil (757). The store `jars` is what is left to burn, in jars: each one brought home is poured into it once, the causeway
and the walks draw on it while it burns, and r_jar says how many lamp-nights a jar is."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Value
from ...design.effects import Effect, On, StoreTarget
from ...design.ids import EffectId
from ...engine.core.ids import StoreId
from ...engine.core.segments import Segment
from ...engine.core.units import QUANTITY_SCALE
from ..state import Economy

JARS = StoreId("jars")
R_JAR = EffectId("iv-5/r_jar")
POURED = "jars:poured"
"""A tally: the jars brought home that have gone into the store. A save from before it was kept has burned none."""


def _left(economy: Economy) -> int:
    """In engine units."""
    return economy.stores[JARS].start_value if JARS in economy.stores else 0


def brought(economy: Economy, jars: Value) -> Economy:
    """With every jar of the `jars` brought home that isn't in the store yet. The same economy where there is none."""
    had = economy.tallies.get(POURED, 0)
    if not isinstance(jars, int) or jars <= had:
        return economy
    stores = {**economy.stores, JARS: Segment(economy.time, _left(economy) + (jars - had) * QUANTITY_SCALE, 0)}
    return replace(economy, stores={s: stores[s] for s in sorted(stores)}, tallies={**economy.tallies, POURED: jars})


def all_burned(economy: Economy) -> bool:
    return POURED in economy.tallies and not _left(economy)


def lamp_nights_left(economy: Economy, effects: Mapping[EffectId, Effect]) -> Fraction:
    worth = effects[R_JAR].amount
    assert isinstance(worth, Fraction)
    return Fraction(_left(economy), QUANTITY_SCALE) * worth


def in_jars(effect: Effect, effects: Mapping[EffectId, Effect]) -> Effect:
    """A need of the jars that the sheets count in lamp-nights, as the jars it takes."""
    jar = effects.get(R_JAR)
    if jar is None or effect.on is not On.NEED or effect.reaches != (StoreTarget(JARS),) or effect.unit != jar.unit:
        return effect
    assert isinstance(effect.amount, Fraction) and isinstance(jar.amount, Fraction)
    return replace(effect, amount=effect.amount / jar.amount, unit=None)
