"""Laying a load, by the player's tap, a rule of theirs or an entry of Next. The game never lays one."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.floors import spare
from ..limits.rooms import has_room
from ..needs.rules_over import live_taps
from ..stages import held_word, only_takes
from ..state import Economy, Queued, QueuedTap
from ..stores import Town, amount_in, cap, line_use, put, shut
from .lying import by_load, count_of, dries_until, lies


def price(card: Card) -> Mapping[StoreId, int]:
    """What a load takes from the stores, in engine units: `load` of the first thing, and of any other what goes with that."""
    work = card.standing
    assert work is not None and work.load is not None
    loads = Fraction(work.load) / work.takes[0][1]
    return {store: int(n * loads * QUANTITY_SCALE) for store, n in work.takes}


def short(town: Town, card: Card) -> Mapping[StoreId, int]:
    """What the stores lack for a load, less what started jobs still want of them (852)."""
    return {store: less for store, n in price(card).items() if (less := n - spare(town, store)) > 0}


def stands(town: Town, card: Card) -> bool:
    """It is there to be asked for: no flag keeps it back, and nothing has taken its place."""
    gone = shut(town, card) or card.standing is not None and card.standing.retired_by is not None and town.facts.holds(card.standing.retired_by)
    return town.facts.holds(card.when) and not gone and held_word(town.plan.catalogue, town.facts, card.id) is None


def free(town: Town, card: Card) -> bool:
    """It stands, nothing lies on it, and there is room for what it makes."""
    return stands(town, card) and not taken(town, card) and has_room(town, card)


def taken(town: Town, card: Card) -> bool:
    """Something is drying there."""
    return bool(lies(town.economy.stores, card)) or dries_until(town.economy.cards, town.plan.catalogue, card) is not None


def can_lay(town: Town, card: Card) -> bool:
    return by_load(card) and free(town, card) and not short(town, card)


def laid(town: Town, card: Card) -> Economy:
    economy, taken = town.economy, price(card)
    stores = {**economy.stores, **{store: put(amount_in(economy, store) - n, economy.time) for store, n in taken.items()}}
    assert card.standing is not None
    stores[count_of(card)] = put(taken[card.standing.takes[0][0]], economy.time)
    return replace(economy, stores=stores, pauses=tuple(p for p in economy.pauses if p.store != count_of(card)))


def of_loads(town: Town, entry: Queued) -> bool:
    """An entry of Next for a job laid a load at a time: it wants no hands, and `began` says that its own load lies there."""
    return isinstance(entry, QueuedTap) and by_load(town.plan.catalogue.cards[entry.card])


def beside(town: Town, entry: Queued) -> bool:
    """An entry of Next that wants no hands, so that it starts whatever stands above it and stops nothing under it: a load, a job that only
    takes something (1101), or a party that an answer sends (SC81)."""
    if not isinstance(entry, QueuedTap):
        return False
    card = town.plan.catalogue.cards[entry.card]
    return by_load(card) or only_takes(card, town.facts) or isinstance(card.doer, ByParty)


def lay_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What a store crosses as the next load of a rule or an entry can be laid, as measures.Turn."""
    asked = [card for _, card in live_taps(town)]
    asked += [entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedTap)]
    cards = {card: town.plan.catalogue.cards[card] for card in asked}
    ruled = [card for card in cards.values() if by_load(card) and card.standing]
    room = [(store, cap(town, store)) for card in ruled if card.standing for store, _ in card.standing.makes]
    return room + [(store, n + amount_in(town.economy, store) - spare(town, store)) for card in ruled if free(town, card) for store, n in price(card).items()]


def brings(card: Card) -> Mapping[StoreId, int]:
    """What a load comes to, in engine units: a rate that slows the job slows what it takes too, so nothing of it is lost."""
    work = card.standing
    assert work is not None and work.load is not None
    loads = Fraction(work.load) / work.takes[0][1]
    return {store: int(n * loads * QUANTITY_SCALE) for store, n in work.makes}


def seconds(town: Town, card: Card) -> int | None:
    """How long a whole load takes at the pace of now. None while it stands still."""
    work = price(card)[card.standing.takes[0][0]] if card.standing else 0
    lying = replace(town, economy=replace(town.economy, stores={**town.economy.stores, count_of(card): put(work, town.economy.time)}))
    use = line_use(lying, card, False)
    pace = dict(use.takes).get(count_of(card), Fraction(0)) if use else Fraction(0)
    return math.ceil(work * 3600 / (pace * QUANTITY_SCALE)) if pace > 0 else None
