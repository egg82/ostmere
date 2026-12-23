"""The head of the page: the goal, the season and the stores (SC44 to SC46)."""
import math
from fractions import Fraction

from ...design.conditions import Fact
from ...design.records import Slot
from ...economy.loop import reaches
from ...engine.core.ids import StoreId
from ...engine.core.segments import Segment
from ...engine.core.units import RATE_SCALE
from ...story.lines import speaks
from ...story.state import Season
from ..screen import SeasonView, StoreView
from .desk import Desk


def goal(d: Desk) -> str | None:
    """The first that holds, from the latest stretch to have opened of those with any. None: none does."""
    order = {s.id: s.order for s in d.catalogue.stretches if s.id in d.save.story.opened}
    wrote = [line for line in d.catalogue.lines.get(Slot.GOAL, ()) if line.stretch in order]
    if not wrote:
        return None
    latest = max((line.stretch for line in wrote), key=lambda s: order[s])
    return next((d.text(line) for line in wrote if line.stretch == latest and speaks(line, d.facts)), "") or None


def season(d: Desk) -> SeasonView:
    now, clock = d.facts.value((Fact.STATE, "season")), d.save.story.season
    counting = clock.phase is Season.COUNTING and clock.ends_dawn is not None and not d.held
    left = max(0, clock.ends_dawn - d.save.calendar.days) if counting and clock.ends_dawn is not None else None
    return SeasonView(d.words.own.get(f"season:{now}"), (), None, left)


def stores(d: Desk) -> tuple[StoreView, ...]:
    return tuple(_store(d, store) for store in d.stores)


def _added_up(named: tuple[tuple[str | None, int], ...], whole: int) -> tuple[tuple[str | None, int], ...]:
    """The rows with what they leave of the rate, so they add up to it. What rounding alone would leave goes on the largest."""
    rest = whole - sum(by for _, by in named)
    if abs(rest) >= len(named):
        return (*named, (None, rest)) if rest else named
    at = max(range(len(named)), key=lambda n: abs(named[n][1]))
    return tuple((source, by + rest if n == at else by) for n, (source, by) in enumerate(named))


def _store(d: Desk, store: StoreId) -> StoreView:
    economy, shown = d.save.economy, {c.id for c in d.cards}
    lines = [line for line in d.at.table.lines if line.store == store and line.gets]
    of: dict[str, Fraction] = {}
    for line in lines:
        if line.source in shown:
            of[str(line.source)] = of.get(str(line.source), Fraction(0)) + line.gets
    named: tuple[tuple[str | None, int], ...] = tuple((source, math.floor(by * RATE_SCALE)) for source, by in of.items())
    makes = tuple(card.id for card in d.cards if card.standing and any(s == store for s, _ in card.standing.makes))
    seg, new = economy.stores.get(store), store not in d.real.page.looked.stores
    if seg is None:
        return StoreView(store, None, None, None, (), makes, (), None, None, new)
    rate, cap = d.at.table.rates.get(store, Fraction(0)), d.at.caps.get(store)
    whole, there = math.floor(rate * RATE_SCALE), seg.start_value
    named = _added_up(named, whole)
    fills = None if cap is None or cap <= there or rate <= 0 else reaches(rate, economy.time, cap - there)
    empties = None if rate >= 0 or there == 0 else reaches(rate, economy.time, -there)
    limit = None if not whole else max(cap, there) if whole > 0 and cap is not None else 0 if whole < 0 else None
    return StoreView(store, None, Segment(economy.time, there, whole, limit), cap, named, makes, (),
                     None if fills is None else economy.time + fills, None if empties is None else economy.time + empties, new)
