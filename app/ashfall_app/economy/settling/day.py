"""What a store does over a whole day, dark hours included, at what is burned or eaten and what comes in now (ruling 467): the one
rate by which a store is said to go down, and to last."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...engine.core.ids import CardId, StoreId
from ..limits.rooms import running_now
from ..limits.spared import spared
from ..plan import NIGHTFALL
from ..shares import NONE, Held, Source, Table, Use, Worker
from ..stores import Town, acts, amounts

type Asked = tuple[tuple[Use, ...], tuple[Worker, ...], Mapping[StoreId, Held], Mapping[CardId, Fraction]]
"""What a table is settled from."""
HALF = NIGHTFALL // 3_600
"""The hours of a day's light, and of its dark."""


@dataclass(frozen=True)
class Day:
    """Items over one day."""

    draws: Fraction
    comes: Fraction
    by: Mapping[Source, Fraction]
    """What of `comes` each line of the table brings. A night's own is in none."""


def brought(town: Town) -> Mapping[StoreId, Fraction]:
    """What a night brings in at the dawn that ends it."""
    out: dict[StoreId, Fraction] = {}
    for effect in town.plan.nightly:
        for store, n in amounts(town, effect) if effect.id not in spared(town.plan.nightly) and acts(town, effect) else ():
            if n > 0:
                out[store] = out.get(store, NONE) + n
    return out


def a_day(town: Town, asked: Asked, settle: Callable[[Asked], Table], store: StoreId) -> Day:
    """The store is taken as having room, or a full one would look as if nothing came into it."""
    _, workers, held, room = asked
    if store in held:
        held = {**held, store: replace(held[store], full=False, eases=False, over=False)}
    draws, comes, by = NONE, brought(town).get(store, NONE), dict[Source, Fraction]()
    now = town.economy.time
    for dark in (False, True):
        if dark is (now >= town.economy.dusk):
            running = asked[0]
        else:
            running = running_now(replace(town, economy=replace(town.economy, dusk=now if dark else now + 1)), workers)
        table = settle((running, workers, held, room))
        draws += HALF * table.draws(store)
        for line in table.lines:
            if line.store == store and line.want > 0:
                comes += HALF * line.gets
                by[line.source] = by.get(line.source, NONE) + HALF * line.gets
    return Day(draws, comes, by)
