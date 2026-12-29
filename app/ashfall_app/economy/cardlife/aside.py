"""What a job that the player has started still wants of a store is set aside in its pile, before a line that works by itself
takes it (852). The job started first has it first, and the player's own lines are not held back."""
from collections.abc import Collection, Mapping
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId, StoreId
from ..hands.days import only
from ..hands.mixes import shares_now
from ..limits.floors import spare
from ..stages import goes_on
from ..state import CardState, Day, Economy, QueuedRun, QueuedTap, TapRule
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
    """Those tapped, or with a share in a mix that is on, or that comes on again after the one round of a line that has the hands. The
    lines and loads of rules and of Next are left out: whether one can begin asks for its room, and that asks here. Asked of all the cards at once:
    everybody's shares are worked out for it."""
    economy = town.economy
    tapped = frozenset(card for card in cards if economy.cards.get(card, CardState()).tapped)
    if len(tapped) == len(set(cards)):
        return tapped
    queue = tuple(entry for entry in economy.orders.queue
                  if not (isinstance(entry, QueuedRun | QueuedTap) and town.plan.catalogue.cards[entry.card].standing))
    days = {who: _without_lines(town, each) for who, each in economy.days.items()}
    if PLAYER in days:
        days[PLAYER] = replace(days[PLAYER], tap=None)
    after = replace(town, economy=replace(economy, days=days, orders=replace(economy.orders, queue=queue)))
    shared = {card for who in days for card, share in shares_now(after, who).items() if share > 0}
    return tapped | shared.intersection(cards)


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
    wants it and waits for nothing but stores and the hands. Where that is a line or a load, which have no pile, it gathers for none (1102)."""
    from ..settling.free import next_price, waits_for_more  # deferred: free -> days -> ... -> here
    wants = {key: n for key, n in wants.items() if key[1] in stores}
    ends = with_an_end(town, wants)
    out = dict(first_started(town, ends, stores)) if ends else {}
    held = set[StoreId]()
    for entry in town.economy.orders.queue if {store for _, store in wants} - out.keys() else ():
        if isinstance(entry, QueuedTap) and not town.plan.catalogue.cards[entry.card].standing:
            its = [s for c, s in wants if c == entry.card and s not in out and s not in held]
            out |= {} if not its or waits_for_more(town, entry) else dict.fromkeys(its, entry.card)
        elif isinstance(entry, QueuedTap | QueuedRun):
            held |= next_price(town, entry).keys()
    return out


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
    wants = wanting(town)
    found = _wanted(town, wants, lines) if lines and wants else []
    was = {name: CardId(name.removeprefix(SINCE)) for name in economy.tallies if name.startswith(SINCE)}
    still = on_the_way(town, set(was.values()))
    gone = [name for name, card in was.items() if card not in still]
    since = {SINCE + card: economy.tallies.get(SINCE + card, economy.time) for card, _ in found}
    if gone or any(name not in economy.tallies for name in since):
        economy = replace(economy, tallies={n: t for n, t in {**economy.tallies, **since}.items() if n not in gone})
    for card, store in found:
        now = replace(town, economy=economy)
        if (some := min(wants[card, store], spare(now, store))) > 0:
            state = economy.cards.get(card, CardState())
            economy = replace(economy, stores={**economy.stores, store: put(amount_in(economy, store) - some, economy.time)},
                              cards={**economy.cards, card: replace(state, pile={**state.pile, store: state.pile.get(store, 0) + some})})
    return economy
