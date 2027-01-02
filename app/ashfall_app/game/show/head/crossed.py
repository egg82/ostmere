"""When a store crosses a mark at the rate of now, and when a need of the town comes or goes or a job runs out by that."""
from collections.abc import Iterable
from dataclasses import replace
from fractions import Fraction

from ....design.parts.town_needs import FiresOut, StoreEmpty
from ....economy.limits.floors import floor
from ....economy.loads.laying import can_lay
from ....economy.loads.lying import by_load, count_of, lies
from ....economy.needs.rules_over import live_taps
from ....economy.needs.town import fires_out, handed, turns
from ....economy.nights.weekly import lots_due
from ....economy.settling.instant import Instant
from ....economy.settling.spans import reaches
from ....economy.shares import NONE, parted
from ....economy.stores import Town, amount_in, open_backings, put
from ....engine.core.ids import CardId, StoreId


def needs(at: Instant) -> Iterable[int | None]:
    """When hunger, or a fire with nothing to burn, comes or goes, at the rates of now (EN56)."""
    town = at.town
    if not handed(town):
        return
    marks = dict(turns(town))
    for need in town.plan.catalogue.town_needs:
        for entry in need.on:
            if not town.facts.holds(entry.when):
                continue
            match entry.brought:
                case StoreEmpty(store):
                    yield second(at, store, marks.get(store, 1))
                case FiresOut(count, of) if fires_out(at.table, of) < count:
                    yield from (_burnt(at, line.store) for line in at.table.lines if line.source in of and line.want < 0 and line.gets)
                case _:
                    pass


def _burnt(at: Instant, store: StoreId) -> int | None:
    """When a fire that burns of the store has nothing: as it is at nothing, or with nothing there as the loads that bring to it end."""
    if amount_in(at.town.economy, store):
        return second(at, store, 1)
    ends = [_load_end(at, CardId(line.source)) for line in at.table.lines if line.store == store and line.gets > 0]
    known = [end for end in ends if end is not None]
    return max(known) if known and len(known) == len(ends) else None


def _load_end(at: Instant, name: CardId) -> int | None:
    """When the load that lies on the job ends and no rule can lay the next."""
    town = at.town
    card = town.plan.catalogue.cards.get(name)
    if card is None or not by_load(card):
        return None
    ruled = any(card.id == ruled for _, ruled in live_taps(town))
    if ruled and can_lay(with_amount(town, count_of(card), 0), card):
        return None
    return reaches(at.table.rates.get(count_of(card), NONE), town.economy.time, -lies(town.economy.stores, card))


def run_dry(at: Instant) -> Iterable[tuple[int, list[tuple[StoreId, Fraction]]]]:
    """A store comes to the least that is kept of it before a week's lots bring more, and what its part of what still comes in doesn't feed
    slows or stops, whoever does it: how much more of each store there is an hour by each line then. A full store holds back what comes in, a
    low one doesn't; what a taker itself brings back isn't counted."""
    town, backed, due = at.town, {b.store for b in open_backings(at.town)}, lots_due(at.town)
    for store, rate in at.table.rates.items():
        if rate >= 0 or store in backed or (when := second(at, store, floor(town, store) + 1)) is None or when >= due.get(store, when + 1):
            continue
        lines = [line for line in at.table.lines if line.store == store]
        takes = {line.source: line for line in lines if line.gets < 0}
        comes = sum((line.want for line in lines if line.want > 0 and line.source not in takes), NONE)
        left = parted(comes, {source: -line.gets for source, line in takes.items()}, town.economy.orders.splits.get(store, {}))
        fed = {source: left[source] / -line.want for source, line in takes.items()}   # of its full pace
        yield when, [(line.store, line.want * fed[line.source] - line.gets) for line in at.table.lines
                     if line.source in fed and abs(line.want) * fed[line.source] < abs(line.gets)]


def second(at: Instant, store: StoreId, mark: int) -> int | None:
    """When the store crosses the mark at the rate of now, as `crossings` has it."""
    rate, now = at.table.rates.get(store, NONE), at.town.economy.time
    if not rate:
        return None
    found = reaches(rate, now, (mark if rate > 0 else mark - 1) - amount_in(at.town.economy, store))
    return found if found is not None and found > now else None


def with_amount(town: Town, store: StoreId, amount: int) -> Town:
    stores = {**town.economy.stores, store: put(amount, town.economy.time)}
    return replace(town, economy=replace(town.economy, stores=stores))
