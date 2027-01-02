"""Whether a card can be put into Next, and when it could start (SC22)."""
import math
from collections.abc import Mapping
from fractions import Fraction

from ....design.cards import Card
from ....design.ids import OPENING, PLAYER
from ....economy.cardlife.same_stay import lines_up, takes_one_more
from ....economy.cards import Wait, asks, is_open, paces, state_of, waits
from ....economy.hands.by_share import lent
from ....economy.hands.claims import going
from ....economy.hands.cut_in import busy_with, line_held
from ....economy.hands.days import waits_of
from ....economy.hands.heads import away
from ....economy.hands.line_runs import full_at, needs_of, price_of, rest_of
from ....economy.hands.mixes import rule_holds, runs
from ....economy.hands.times import round_now
from ....economy.hands.people import anothers
from ....economy.limits.cellar import cap_at
from ....economy.limits.floors import floor, spare
from ....economy.limits.rule_lines import lines
from ....economy.loads.laying import stands
from ....economy.settling.free import freed_at
from ....economy.settling.notch import ends_at
from ....economy.settling.spans import reaches
from ....economy.placing.party_waits import waits_for_press
from ....economy.stages import under_way
from ....economy.state import Day, OnStore
from ....economy.stores import Town, amount_in
from ....engine.core.ids import CardId, StoreId
from ....engine.core.units import RATE_SCALE
from ...actions import Why
from ...work import Queueing, queues_as
from ..desk import Desk
from ..head.over import hands_leave, soonest
from ..head.store import before, rate_ends
from ..picked import held_off, lacks


def may_queue(town: Town, card: Card, nobody_on: bool) -> bool:
    """It can't be tapped now, and waits for nothing but stores or the hands. A full store is a store too. A card left under way waits for
    the hands, unless a tap would give it them now, and after the opening so does one that others are on. Never another crew's job, and nothing
    while the player is out or in bed. A trip of theirs, only while it is short, or where it and
    another job in its street could be one stay (EN92). A load can be asked for whatever lies there and whatever the stores hold."""
    kind, lacking = queues_as(card, town.facts), lacks(town, card)
    if kind is Queueing.LOAD:
        return stands(town, card) and not away(town, card)
    if waits_for_press(town, card):
        return Wait.PILE in waits(town, card) or lines_up(town, card)
    if takes_one_more(town, card):
        return True
    if kind is None or card.id in anothers(town) or lacking and (lacking.people or lacking.why is Why.HURT):
        return False
    if kind is Queueing.RUN:
        return lacking is not None and needs_of(town, rest_of(town.economy, card.id)) is not None
    state = state_of(town.economy, card.id)
    if under_way(state) and card.stretch != OPENING:
        return is_open(town, card) and lacking is not None and busy_with(town) != card.id
    if under_way(state):
        return nobody_on and not (lent(town, card) and lacking is None)
    return is_open(town, card) and lacking is not None and set(waits(town, card)) <= {Wait.TAP, Wait.PILE, Wait.HELD}


def opens_at(d: Desk, card: Card, ready: Mapping[CardId, int], nobody_on: bool) -> int | None:
    """When a card that may be queued could be tapped, as things go now. None for a line that only lacks room, and where nobody can say."""
    town = d.at.town
    if held_off(town, card) or queues_as(card, d.facts) is Queueing.LOAD or not may_queue(town, card, nobody_on):
        return None
    if queues_as(card, d.facts) is Queueing.RUN:
        held = line_held(town, card)
        return _done_at(d, held, ready) if held else _paid_at(d, price_of(town, card.id), card)
    state = state_of(town.economy, card.id)
    if under_way(state):
        return _done_at(d, busy_with(town), ready)
    if Wait.PILE not in waits(town, card):
        lacking = lacks(town, card)
        return _done_at(d, lacking.card if lacking else None, ready)
    return _paid_at(d, {store: n - state.pile.get(store, 0) for store, n in asks(town, card, None).items()}, card)


def _paid_at(d: Desk, takes: Mapping[StoreId, int], card: Card) -> int | None:
    """When the stores hold all of it that they are short of now."""
    times = [_there(d, store, n, card) for store, n in takes.items() if n > spare(d.at.town, store, card)]
    known = [t for t in times if t is not None]
    return max(known) if known and len(known) == len(times) else None


def gathered_at(d: Desk, card: Card, takes: Mapping[StoreId, int], laid: Mapping[StoreId, int]) -> dict[StoreId, tuple[int, int | None]]:
    """For each store that is short and fills the card's pile, what comes in to the two in a second and when they will hold what is asked of it. None: nobody can say."""
    return {store: (math.floor(_comes_in(d, store, card) * RATE_SCALE), _there(d, store, n - laid.get(store, 0), card)) for store, n in takes.items()
            if (card.id, store) in d.at.table.piles and n - laid.get(store, 0) > spare(d.at.town, store, card)}


def step_ends_at(d: Desk, card: Card, ready: Mapping[CardId, int]) -> int | None:
    """When the player's hands leave the job that a tap, Next or a rule has them on."""
    if going(d.at.town.economy) or runs(d.at.town, PLAYER).card != card.id:
        return None
    now = round_now(d.at.town, d.at.table.each, card)
    return soonest(now[1], hands_leave(d, card)) if now else _done_at(d, card.id, ready)


def _done_at(d: Desk, card: CardId | None, ready: Mapping[CardId, int]) -> int | None:
    """When the card that has the hands lets them go: a line's run as its bar is full, a build at the end of its step."""
    if card is None:
        return None
    town = d.at.town
    end = full_at(town, d.at.table.each) or ends_at(town, paces(town, d.at.table.hands))
    return soonest(ready.get(card) if end is None else end, hands_leave(d, town.plan.catalogue.cards[card]))


def _comes_in(d: Desk, store: StoreId, card: Card) -> Fraction:
    """To the store, and to the card's pile of it."""
    return d.at.table.rates.get(store, Fraction(0)) + d.at.table.piles.get((card.id, store), Fraction(0))


def _there(d: Desk, store: StoreId, takes: int, card: Card) -> int | None:
    """When the store can pay that. None: it doesn't rise, has no room for it, a rule that is on lets go of it before then, or its
    rate ends before then (953)."""
    town, cap = d.at.town, d.at.caps.get(store)
    need = takes + floor(town, store, card)
    if cap is not None and need > cap:
        return None
    day = town.economy.days.get(PLAYER, Day(None))
    on = [(rule, when) for i, rule in enumerate(day.rules) if rule_holds(town, day, i) for when in waits_of(rule)]
    if any(isinstance(w, OnStore) and w.store == store and not w.over and freed_at(town, store, lines(town, rule, w)[1]) < need for rule, w in on):
        return None
    when = reaches(_comes_in(d, store, card), d.save.economy.time, need - amount_in(town.economy, store))
    return None if when is not None and need > cap_at(town, d.at.table, store, when) else before(rate_ends(d, d.at, store, True), when)
