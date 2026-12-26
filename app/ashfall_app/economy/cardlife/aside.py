"""What a job that the player has started still wants of a store is set aside in its pile, before a line that works by itself
takes it (852). The job started first has it first, and the player's own lines are not held back."""
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId, StoreId
from ..hands.mixes import has_share
from ..limits.floors import spare
from ..state import CardState, Day, Economy, QueuedRun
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


def _started(town: Town, card: CardId) -> bool:
    """Tapped, or with a share in a mix that is on."""
    return town.economy.cards.get(card, CardState()).tapped or any(has_share(town, who, card) for who in town.economy.days)


def started(town: Town, card: CardId) -> bool:
    """The same, whatever line has the hands for its one round: a mix comes on again after it."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    queue = tuple(entry for entry in economy.orders.queue if not isinstance(entry, QueuedRun))
    days = {**economy.days, PLAYER: replace(day, tap=None)} if PLAYER in economy.days else economy.days
    return _started(replace(town, economy=replace(economy, days=days, orders=replace(economy.orders, queue=queue))), card)


def _first(town: Town, card: Card) -> int:
    return town.economy.tallies.get(SINCE + card.id, town.economy.time)


def _wanted(town: Town, wants: Mapping[tuple[CardId, StoreId], int], lines: Mapping[StoreId, object]) -> list[tuple[CardId, StoreId]]:
    """Of the piles of started jobs, those of a store that a line takes by itself, in the order they have it."""
    open_ = [(card, store) for card in sorted(town.builds, key=lambda c: _first(town, c)) for store in lines
             if (card.id, store) in wants]
    return [(card.id, store) for card, store in open_ if _started(town, card.id)]


def kept(town: Town, wants: Mapping[tuple[CardId, StoreId], int]) -> Mapping[StoreId, tuple[CardId, tuple[CardId, ...]]]:
    """By store, the job that what comes in goes to now, and the lines that leave it to that job."""
    lines = _alone(town)
    out: dict[StoreId, tuple[CardId, tuple[CardId, ...]]] = {}
    for card, store in _wanted(town, wants, lines) if lines else ():
        out.setdefault(store, (card, lines[store]))
    return out


def set_aside(town: Town) -> Economy:
    """What already lies in such a store goes into the piles, and each job is written down as started while it is."""
    economy, lines = town.economy, _alone(town)
    wants = wanting(town)
    found = _wanted(town, wants, lines) if lines and wants else []
    gone = [name for name in economy.tallies if name.startswith(SINCE) and not _started(town, CardId(name.removeprefix(SINCE)))]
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
