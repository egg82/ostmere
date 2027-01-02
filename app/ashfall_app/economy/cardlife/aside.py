"""What a job that the player has started still wants of a store is set aside in its pile, before a line that works by itself
takes it (852). The job started first has it first, and the player's own lines are not held back."""
from collections.abc import Collection, Mapping
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId, StoreId
from ..hands.days import only
from ..hands.mixes import shares_now
from ..limits.floors import floor, spare
from ..settling.once import once
from ..stages import goes_on
from ..state import UNTOUCHED, Day, Economy, QueuedRun, QueuedTap, TapRule
from ..stores import Town, amount_in, put
from .piles import wanting

SINCE = "aside:"
"""A tally for each such job: when it was first seen to be started."""


def _alone(town: Town) -> Mapping[StoreId, tuple[CardId, ...]]:
    """The lines that work by themselves now, by what they take."""
    out: dict[StoreId, tuple[CardId, ...]] = {}
    for card in town.facts.holding(town.plan.gated_standing):
        if card.standing and card.standing.by_itself:
            for store, _ in card.standing.takes:
                out[store] = (*out.get(store, ()), card.id)
    return out


def on_the_way(town: Town, cards: Collection[CardId]) -> frozenset[CardId]:
    """Those tapped, or `_shared`."""
    tapped = frozenset(card for card in cards if town.economy.cards.get(card, UNTOUCHED).tapped)
    return tapped if len(tapped) == len(set(cards)) else tapped | _shared(town).intersection(cards)


@once
def _shared(town: Town) -> frozenset[CardId]:
    """Those with a share in a mix that is on, or that comes on again after the one round of a line that has the hands. The
    lines and loads of rules and of Next are left out: whether one can begin asks for its room, and that asks here."""
    from ..hands.people import folk_of  # deferred: people -> cards -> ... -> here
    economy = town.economy
    queue = tuple(entry for entry in economy.orders.queue
                  if not (isinstance(entry, QueuedRun | QueuedTap) and town.plan.catalogue.cards[entry.card].standing))
    days = {who: _without_lines(town, each) for who, each in economy.days.items()}
    if PLAYER in days:
        days[PLAYER] = replace(days[PLAYER], tap=None)
    after = replace(town, economy=replace(economy, days=days, orders=replace(economy.orders, queue=queue)))
    return frozenset(card for who in days for able in folk_of(town).asked_of(who, days[who]) for card, share in shares_now(after, who, able).items() if share > 0)


def _without_lines(town: Town, day: Day) -> Day:
    return only(day, [n for n, rule in enumerate(day.rules) if not (isinstance(rule, TapRule) and town.plan.catalogue.cards[rule.card].standing)])


def _first(town: Town, card: Card) -> int:
    return town.economy.tallies.get(SINCE + card.id, town.economy.time)


def _wanted(town: Town, wants: Mapping[tuple[CardId, StoreId], int], lines: Mapping[StoreId, object]) -> list[tuple[CardId, StoreId]]:
    """Of the piles of started jobs, those of a store that a line takes by itself, in the order they have it."""
    open_ = [(card, store) for card in sorted(town.builds, key=lambda c: _first(town, c)) for store in lines
             if (card.id, store) in wants]
    started = on_the_way(town, {card.id for card, _ in open_})
    return [(card.id, store) for card, store in open_ if card.id in started]


def kept(town: Town, wants: Mapping[tuple[CardId, StoreId], int]) -> Mapping[StoreId, tuple[CardId, tuple[CardId, ...]]]:
    """By store, the job that what comes in goes to now, and the lines that leave it to that job."""
    lines = _alone(town)
    out: dict[StoreId, tuple[CardId, tuple[CardId, ...]]] = {}
    for card, store in _wanted(town, wants, lines) if lines else ():
        out.setdefault(store, (card, lines[store]))
    return out


def goes_to(town: Town, wants: Mapping[tuple[CardId, StoreId], int], store: StoreId) -> CardId | None:
    """The one job that a full store's spare goes whole to (863): the job started first where a line that works by itself takes the
    store too (852), and else the first of the plan. Where none has started, the first entry of Next that waits for it (1100)."""
    if (first := kept(town, wants).get(store)) is not None:
        return first[0]
    return first_started(town, wants, (store,)).get(store) or gathers(town, wants, (store,)).get(store)


def with_an_end(town: Town, wants: Mapping[tuple[CardId, StoreId], int]) -> Mapping[tuple[CardId, StoreId], int]:
    """Those of jobs that are done one day. One that is done over and over is what they share a store with, and gathers nothing for its next round
    (1100): it would put half by for itself."""
    return {key: n for key, n in wants.items() if not goes_on(town.plan.catalogue.cards[key[0]])}


def gathers(town: Town, wants: Mapping[tuple[CardId, StoreId], int], stores: Collection[StoreId]) -> Mapping[StoreId, CardId]:
    """By store, the one job that what it wants gathers for (1100): the first of the plan that has started, and else the first entry of Next that
    is short of a store and waits for nothing else but the hands, with what stands above it held (1110). Where that is done over and over, as a line
    or a load is, it has no pile, and the store gathers for none."""
    from ..settling.free import not_held, takes  # deferred: free -> days -> ... -> here
    ends = {key: n for key, n in with_an_end(town, wants).items() if key[1] in stores}
    out = dict(first_started(town, ends, stores)) if ends else {}
    if not {store for _, store in ends} - out.keys():
        return out
    piles, left, held = _taking_in(town, wants), dict[StoreId, int](), set[StoreId]()
    for entry in (e for e in town.economy.orders.queue if isinstance(e, QueuedTap | QueuedRun)):
        asked, card = takes(town, entry, piles), town.plan.catalogue.cards[entry.card]
        there = {store: left.get(store, amount_in(town.economy, store)) for store in asked}
        left |= {store: not_held(there[store], n, floor(town, store, card)) for store, n in asked.items()}
        if any(n > there[store] - floor(town, store, card) for store, n in asked.items()):
            out |= {store: entry.card for store in asked if (entry.card, store) in ends and store not in out and store not in held}
            held |= asked.keys()
    return out


def _taking_in(town: Town, wants: Mapping[tuple[CardId, StoreId], int]) -> frozenset[StoreId]:
    """The stores whose spare some job's pile takes, whichever it is: which one asks who waits for room, and that asks this."""
    from ..settling.free import waits_for_more  # deferred, as in `gathers`
    ahead = {entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedTap) and not goes_on(town.plan.catalogue.cards[entry.card])
             and not waits_for_more(town, entry)}
    return frozenset(store for card, store in wants if card in ahead) | first_started(town, wants, {store for _, store in wants}).keys()


def first_started(town: Town, wants: Mapping[tuple[CardId, StoreId], int], stores: Collection[StoreId]) -> Mapping[StoreId, CardId]:
    """By store, the first of the plan that wants it and has started."""
    open_ = [(card, store) for card, store in wants if store in stores]
    started, out = on_the_way(town, {card for card, _ in open_}), dict[StoreId, CardId]()
    for card, store in open_:
        if card in started:
            out.setdefault(store, card)
    return out


def set_aside(town: Town) -> Economy:
    """What already lies in such a store goes into the piles, and each job is written down as started while it is."""
    economy, lines = town.economy, _alone(town)
    wants = wanting(town) if lines else dict[tuple[CardId, StoreId], int]()
    found = _wanted(town, wants, lines) if wants else []
    was = {name: CardId(name.removeprefix(SINCE)) for name in economy.tallies if name.startswith(SINCE)}
    still = on_the_way(town, set(was.values()))
    gone = [name for name, card in was.items() if card not in still]
    since = {SINCE + card: economy.tallies.get(SINCE + card, economy.time) for card, _ in found}
    if gone or any(name not in economy.tallies for name in since):
        economy = replace(economy, tallies={n: t for n, t in {**economy.tallies, **since}.items() if n not in gone})
    for card, store in found:
        now = replace(town, economy=economy)
        if (some := min(wants[card, store], spare(now, store, town.plan.catalogue.cards[card]))) > 0:
            state = economy.cards.get(card, UNTOUCHED)
            economy = replace(economy, stores={**economy.stores, store: put(amount_in(economy, store) - some, economy.time)},
                              cards={**economy.cards, card: replace(state, pile={**state.pile, store: state.pile.get(store, 0) + some})})
    return economy
