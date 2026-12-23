"""Everybody's day: mixes, rules, claims and what a full store wastes (SC41 to SC43)."""
import math

from ...design.ids import PLAYER, CrewId, PersonId
from ...economy.bill.prices import on_list
from ...economy.hands.bar import bar_of
from ...economy.hands.mixes import retired_in, runs
from ...economy.hands.people import in_town
from ...economy.shares import NONE
from ...economy.state import CardShare, Day, Mix, MixRule, Orders
from ...engine.core.ids import CardId, MixId, StoreId
from ...engine.core.units import RATE_SCALE
from ..screen import ClaimView, DayBar
from ..work import DayView
from .desk import Desk

ALL = 10_000
"""A whole day, in basis points."""


def mixes(d: Desk) -> tuple[Mix, ...]:
    """The player's own. A card the catalogue has lost is left out."""
    return tuple(Mix(m.id, m.name, tuple(p for p in m.parts if not isinstance(p, CardShare) or p.card in d.catalogue.cards))
                 for m in d.save.economy.mixes)


def greyed(d: Desk) -> dict[MixId, CardId]:
    gone = {m.id: retired_in(d.at.town, m.id) for m in d.save.economy.mixes}
    return {mix: cards[0] for mix, cards in gone.items() if cards}


def days(d: Desk) -> tuple[DayView, ...]:
    """The player's is always there and first, since a first mix is made on it. A crew that the sheets have no word for has no row yet:
    nothing would say whose it is."""
    here = in_town(d.at.town)
    crews = {c.crew for c in d.catalogue.crews if d.facts.holds(c.when) and f"crew:{c.crew}" in d.words.own}
    rows = d.save.economy.days
    people = [PLAYER, *(w for w in here if w in rows and w != PLAYER)]
    return tuple(_day(d, who, who in crews) for who in (*people, *(w for w in rows if w in crews and w not in here)))


def _day(d: Desk, who: PersonId | CrewId, crew: bool) -> DayView:
    day, now, known = d.save.economy.days.get(who, Day(None)), runs(d.at.town, who), {m.id for m in d.save.economy.mixes}
    kept = {n: rule for n, rule in enumerate(day.rules) if isinstance(rule, MixRule) and rule.mix in known}
    place = {n: i for i, n in enumerate(kept)}
    return DayView(who, crew, day.active if day.active in known else None, now.mix if now.mix in known else None, tuple(kept.values()),
                   tuple(place[n] for n in now.passed if n in place), () if crew else _full(d, PersonId(who)))


def bar(d: Desk) -> DayBar:
    """What each claim asks of the player's day. The parts are rounded so that their sum is the sum of the claims, rounded once."""
    of, out, asked, told = bar_of(d.at.town, d.at.workers, d.at.table, PLAYER), list[ClaimView](), NONE, 0
    for claim in of.claims if of else ():
        asked += claim.gets + claim.short
        out.append(ClaimView(claim.source, round(asked * ALL) - told, claim.short > 0))
        told = round(asked * ALL)
    return DayBar(tuple(out), None)


def _full(d: Desk, who: PersonId) -> tuple[tuple[CardId, StoreId, int], ...]:
    """What this one's own work comes to that the full store has no room for."""
    table, shown, out = d.at.table, {c.id for c in d.cards}, list[tuple[CardId, StoreId, int]]()
    mine = table.each.get(who, {})
    for line in table.lines:
        card = CardId(line.source)
        if card in shown and line.store in d.at.full and line.want > line.gets and mine.get(card) and table.wasted.get(card):
            part = mine[card] / table.hands[card]
            out.append((card, line.store, math.floor((line.want - line.gets) * part * RATE_SCALE)))
    return tuple(out)


def orders(d: Desk) -> Orders:
    """The bill's list, and the player's shares of a store that is on screen. The other lists are neutral.py's."""
    splits = {s: kept for s, kept in d.save.economy.orders.splits.items() if s in d.stores}
    return Orders((), (), (), tuple(line.id for line in on_list(d.at.town)), (), splits)
