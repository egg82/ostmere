"""What a store does over a whole day, dark hours included, at what is burned or eaten and what comes in now (ruling 467): the one
rate by which a store is said to go down, and to last."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cached_property

from ...engine.core.ids import CardId, StoreId
from ..limits.rooms import running_now
from ..limits.spared import spared
from ..plan import NIGHTFALL
from ..shares import NONE, Held, Table, Use, Worker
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


def brought(town: Town) -> Mapping[StoreId, Fraction]:
    """What a night brings in at the dawn that ends it."""
    out: dict[StoreId, Fraction] = {}
    for effect in town.plan.nightly:
        for store, n in amounts(town, effect) if effect.id not in spared(town.plan.nightly) and acts(town, effect) else ():
            if n > 0:
                out[store] = out.get(store, NONE) + n
    return out


@dataclass(frozen=True)
class Days:
    """A day of any store at one instant. What runs in the other half of the day is the same whichever store is asked about."""

    town: Town
    asked: Asked
    settle: Callable[[Asked], Table]

    def __call__(self, store: StoreId) -> Day:
        """The store is taken as having room, or a full one would look as if nothing came into it."""
        now, workers, held, room = self.asked
        if store in held:
            held = {**held, store: replace(held[store], full=False, eases=False, over=False)}
        other, came = self._beside if self.town.facts.stands is self.town.made_at else self._work()
        draws, comes = NONE, came.get(store, NONE)
        for running in (now, other):
            table = self.settle((running, workers, held, room))
            draws += HALF * table.draws(store)
            for line in table.lines:
                if line.store == store and line.want > 0:
                    comes += HALF * line.gets
        return Day(draws, comes)

    def over(self, town: Town) -> "Days":
        """The same, for a town that stands as this one does."""
        out = replace(self, town=town)
        if "_beside" in self.__dict__:
            out.__dict__["_beside"] = self._beside
        return out

    @cached_property
    def _beside(self) -> tuple[tuple[Use, ...], Mapping[StoreId, Fraction]]:
        return self._work()

    def _work(self) -> tuple[tuple[Use, ...], Mapping[StoreId, Fraction]]:
        """What runs in the half of the day that it isn't now, and what a night brings."""
        economy = self.town.economy
        turned = replace(economy, dusk=economy.time + 1 if economy.time >= economy.dusk else economy.time)
        return running_now(replace(self.town, economy=turned), self.asked[1]), brought(self.town)
