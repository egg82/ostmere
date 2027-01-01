"""What holds between two events, and what is written down of it: who has run short, which stores are full or shared out in parts, and which rules
a store has set off."""
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.ids import StateId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.state import Pause
from ...engine.core.units import QUANTITY_SCALE
from ..cards import state_of
from ..needs.helps import LACKS, lacking
from ..hands.mixes import latched
from ..hands.heads import crowded, queued_takes, ruled_takes
from ..hands.times import cut_rounds
from .finishing import cut_asked, ruled_tally
from ..limits import cellar
from ..limits.levels import kept
from ..limits.held import SPENT, spent_kept
from ..limits.pot import NO_MEAL
from ..limits.rooms import CROWDED, RULED
from ..measures import FULL
from ..needs import town as town_needs
from ..shares import NONE, Table, Worker
from ..state import Economy
from ..stores import Town, amount_in, is_out
from .counts import lamps_to_keep
from .day import Day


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
    economy = at.town.economy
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
    tallies |= spent_kept(economy, lambda store: an_hour(at, store) if store in at.caps else 0)
    tallies |= town_needs.met(at.town, at.table, lambda store: an_hour(at, store) if store in at.caps else 0)
    return replace(economy, orders=replace(economy.orders, queue=cut_asked(at.town)), pauses=tuple(short), tallies=tallies, days=latched(at.town), parted=frozenset(parted), cards={**economy.cards, **cards})


def an_hour(at: Instant, store: StoreId) -> int:
    """What everything that draws on a store takes in an hour at the pace it asks, or the whole store if that is less."""
    return min(at.caps[store], math.ceil(-sum((x.want for x in at.table.lines if x.store == store and x.want < 0), NONE) * QUANTITY_SCALE))


def _parted(at: Instant, store: StoreId, dry: bool) -> bool:
    """Whether the cards at a store keep to their parts as it moves off empty or off full. They would else start with its first drop
    and be stopped by the next. What is left in one that nothing here fills any more is used.
    Whether what fills it happens to stand still is no reason: two stores could then stop and start each other each second."""
    rate, there, top = at.table.rates.get(store, NONE), amount_in(at.town.economy, store), at.caps[store]
    if (packed := cellar.stays_packed(at.town, at.table, store)) is not None:
        return packed
    if store in at.town.economy.parted and 0 < there < top:
        return store in at.filled and (dry or there >= top - an_hour(at, store))
    held = any(abs(x.gets) < abs(x.want) for x in at.table.lines if x.store == store)
    return held and (there == 0 and dry and rate > 0 or there >= top and rate < 0)


def _paused(at: Instant, store: StoreId) -> list[Pause]:
    """They all start again together, at an hour's worth for the pace they ask, or at a full store if that is less. A rule that passed its job
    over draws on nothing, so the pause stands as it was for it: the rule would else come on again at once."""
    lines = [line for line in at.table.lines if line.store == store and line.want < 0 and (line.source, store) not in at.table.piles]
    before = any(p.store == store for p in at.town.economy.pauses)
    again = min(at.caps[store], math.ceil(-sum((line.want for line in lines), NONE) * QUANTITY_SCALE))
    there = amount_in(at.town.economy, store)
    held = [pause for pause in at.town.economy.pauses if pause.store == store]
    if not lines and held and there < held[0].resume_at and queued_takes(at.town, store):
        return held
    if held and again <= (kept_to := min(at.caps[store], held[0].resume_at)) and there < kept_to and ruled_takes(at.town, store):
        sources = sorted({line.source for line in lines}) or [pause.runner for pause in held]
        return [Pause(CardId(source), store, kept_to) for source in sources]
    if there >= again or there and not before:
        return []
    return [Pause(CardId(line.source), store, again) for line in sorted(lines, key=lambda line: line.source)]
