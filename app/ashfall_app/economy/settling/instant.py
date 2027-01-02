"""What holds between two events, and what is written down of it: who has run short, which stores are full or shared out in parts, and which rules
a store has set off."""
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.conditions import Value
from ...design.ids import StateId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.state import Pause
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.piles import wanting
from ..cards import state_of
from ..needs.helps import LACKS, lacking
from ..hands.mixes import latched
from ..hands.claims import on_owed
from ..hands.heads import crowded, fed_lacks, queued_takes, ruled_takes
from ..hands.times import cut_rounds
from ..answered import had_turn, rules_turn
from .finishing import cut_asked, ruled_tally
from ..limits import cellar
from ..limits.floors import floor, spare
from ..limits.levels import kept
from ..limits.held import SPENT, how_held, spent_kept
from ..limits.pelts import combed
from ..limits.pot import NO_MEAL
from ..limits.rooms import CROWDED, RULED, room_now, running_now
from ..measures import FULL, Seen, counts
from ..needs import town as town_needs
from ..shares import NONE, Table, Worker
from ..state import Economy
from ..stores import Town, amount_in, cap, is_out, open_backings
from .counts import lamps_to_keep
from .day import Day, Days
from .once import answers, once
from .tables import settled_by


@dataclass(frozen=True)
class Instant:
    """All that holds from here to the next event."""

    town: Town
    table: Table
    caps: Mapping[StoreId, int]
    wants: Mapping[tuple[CardId, StoreId], int]
    lacks: Mapping[tuple[CardId, StoreId], int]
    """As `heads.fed_lacks` has it."""
    full: frozenset[StoreId]
    filled: frozenset[StoreId]
    """Those that something in town fills, at whatever pace."""
    workers: tuple[Worker, ...]
    owed: Mapping[int, Fraction]
    """Hands on each of Economy.claims that is being worked off."""
    day: Callable[[StoreId], Day]
    """What a store does over a whole day at this instant."""
    unread: frozenset[StateId] = frozenset()
    """Levels that nobody reads from here to where time stops: neither counted nor stopped for."""


def noted(at: Instant) -> Economy:
    """Who lives off what comes in, since when each store has been full, which states a level has set, and which rules a store has
    set off. A standing card that hands are on stands from now on: its stage is 1 and stays so (format.md, "Standing cards")."""
    economy = cut_asked(at.town, at.table.each)
    economy = economy if rules_turn(economy) else had_turn(economy)
    cards = {card: replace(state_of(economy, card), stage=1) for card, hands in at.table.hands.items()
             if hands and at.town.plan.catalogue.cards[card].standing and not state_of(economy, card).stage}
    short = [pause for store in at.caps if is_out(at.town, store) for pause in _paused(at, store)]
    parted = {store for store in at.caps if _parted(at, store, any(p.store == store for p in short))}
    tallies = {n: t for n, t in town_needs.but_for(economy.tallies).items() if not n.startswith((FULL, RULED, CROWDED, LACKS)) and n != NO_MEAL and n not in SPENT and n not in at.town.plan.catalogue.levels}
    tallies |= {FULL + s: economy.tallies.get(FULL + s, economy.time) for s in sorted(at.full)}
    tallies |= cut_rounds(at.town)
    tallies |= kept(at.town, at.table)
    tallies |= lamps_to_keep(economy, at.town.facts)
    tallies |= ruled_tally(at.town)
    tallies |= crowded(at.town)
    tallies |= lacking(at.town)
    tallies |= spent_kept(replace(at.town, economy=economy), lambda store: an_hour(at, store) if store in at.caps else 0)
    tallies |= town_needs.met(at.town, at.table, lambda store: an_hour(at, store) if store in at.caps else 0)
    return replace(economy, pauses=tuple(short), tallies=tallies, days=latched(at.town), parted=frozenset(parted), cards={**economy.cards, **cards})


def an_hour(at: Instant, store: StoreId) -> int:
    """What everything that draws on a store takes in an hour at the pace it asks, or all it holds above its floor if that is less."""
    return min(at.caps[store] - floor(at.town, store), math.ceil(-sum((x.want for x in at.table.lines if x.store == store and x.want < 0), NONE) * QUANTITY_SCALE))


def _parted(at: Instant, store: StoreId, dry: bool) -> bool:
    """Whether the cards at a store keep to their parts as it moves off its floor or off full. They would else start with its first drop
    and be stopped by the next. What is left in one that nothing here fills any more is used.
    Whether what fills it happens to stand still is no reason: two stores could then stop and start each other each second."""
    rate, there, top = at.table.rates.get(store, NONE), amount_in(at.town.economy, store), at.caps[store]
    if (packed := cellar.stays_packed(at.town, at.table, store)) is not None:
        return packed
    if store in at.town.economy.parted and spare(at.town, store) and there < top:
        return store in at.filled and (dry or there >= top - an_hour(at, store))
    held = any(abs(x.gets) < abs(x.want) for x in at.table.lines if x.store == store)
    return held and (not spare(at.town, store) and dry and rate > 0 or there >= top and rate < 0)


def _paused(at: Instant, store: StoreId) -> list[Pause]:
    """They all start again together, at an hour's worth above the floor for the pace they ask, or at a full store if that is less. A rule that passed its job
    over draws on nothing, so the pause stands as it was for it: the rule would else come on again at once."""
    lines = [line for line in at.table.lines if line.store == store and line.want < 0 and (line.source, store) not in at.table.piles]
    before = any(p.store == store for p in at.town.economy.pauses)
    again = min(at.caps[store], floor(at.town, store) + math.ceil(-sum((line.want for line in lines), NONE) * QUANTITY_SCALE))
    there = amount_in(at.town.economy, store)
    held = [pause for pause in at.town.economy.pauses if pause.store == store]
    if not lines and held and there < held[0].resume_at and queued_takes(at.town, store):
        return held
    if held and again <= (kept_to := min(at.caps[store], held[0].resume_at)) and there < kept_to and ruled_takes(at.town, store):
        sources = sorted({line.source for line in lines}) or [pause.runner for pause in held]
        return [Pause(CardId(source), store, kept_to) for source in sources]
    if there >= again or spare(at.town, store) and not before:
        return []
    return [Pause(CardId(line.source), store, again) for line in sorted(lines, key=lambda line: line.source)]


def instant_of(town: Town, unread: frozenset[StateId]) -> Instant:
    """Over this very town: another that asked may be another loop's, whose facts go on from here."""
    at = _instant(town)
    if at.town is town and not unread:
        return at
    assert isinstance(at.day, Days)
    return replace(at, town=town, day=at.day.over(town), unread=unread)


@once
def _instant(town: Town) -> Instant:
    workers = town.workers(town)
    running, wants = running_now(town, workers), wanting(town)
    behind = {b.reserve for b in open_backings(town)}
    stores = {s for u in running for s, _ in (*u.takes, *u.makes)} | town.economy.stores.keys() | {s for _, s in wants} | behind
    caps = {s: cap(town, s) for s in sorted(stores)}
    held = how_held(town, wants, caps, running, workers)
    full = frozenset(s for s, how in held.items() if how.full and not how.wanted_by)
    filled = frozenset(s for u in running for s, _ in u.makes)
    of = running, workers, held, room_now(town, workers)
    return Instant(town, settled_by(of), caps, wants, fed_lacks(town), full, filled, workers, on_owed(workers), Days(town, of, settled_by))


def counted(at: Instant) -> Mapping[StateId, Value]:
    """Every count but the levels that nobody reads."""
    every = _kept(at, "counted", lambda: counts(Seen(at.town, at.table, at.full, at.workers, at.day)))
    return {state: value for state, value in every.items() if state not in at.unread} if at.unread else every


def written(at: Instant) -> Economy:
    """What is written down of it, by the facts as they stand now. The same economy where nothing is new."""
    def work() -> Economy:
        new = combed(replace(at.town, economy=noted(at)))
        return at.town.economy if new == at.town.economy else new
    return _kept(at, "written", work)


def _kept[T](at: Instant, name: str, work: Callable[[], T]) -> T:
    """A count changes the facts under the instant that it was made from: what is read then is that instant's alone."""
    if at.town.facts.stands is not at.town.made_at:
        return work()
    known = answers(at.town)
    if name not in known:
        known[name] = work()
    return known[name]
