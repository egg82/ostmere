"""The tile of background work that is laid a load at a time: what a load takes and brings, and how far the one that lies there is."""
from dataclasses import replace
from fractions import Fraction

from ....design.cards import Card
from ....economy.loads.laying import price, seconds
from ....economy.loads.lying import by_load, count_of, dries_until, handed_over, lies
from ....economy.settling.spans import reaches
from ....economy.state import QueuedTap
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ...views.choices import CardView
from ...work import CardTap, Matters
from ..desk import Desk


def load_shown(d: Desk, card: Card, made: CardView) -> CardView:
    """While one lies there it says when that is done, unless nothing can be told since it stands still, and there is nothing to tap."""
    if not by_load(card):
        return made
    if left := lies(d.at.town.economy.stores, card):
        return replace(made, ready_at=reaches(_pace(d, card), d.at.town.economy.time, left), one_tap=None, lacks=None, matters=Matters.TIME_LEFT)
    if (until := dries_until(d.at.town.economy.cards, d.catalogue, card)) is not None:
        return replace(made, ready_at=until, one_tap=None, lacks=None, matters=Matters.TIME_LEFT)
    return replace(made, one_tap=None if made.lacks else CardTap.START, tap_takes=seconds(d.at.town, card))


def load_left(d: Desk, card: Card, entry: QueuedTap) -> int | None:
    """What an entry of Next says of the load that lies there: how long it goes on, and with it the entry's others when it is the entry's own, as a run
    says all its rounds. None while nothing lies there or it stands still."""
    now, own = d.at.town.economy.time, entry.began is not None
    if left := lies(d.at.town.economy.stores, card):
        until = reaches(_pace(d, card), now, left)
    else:
        until = dries_until(d.at.town.economy.cards, d.catalogue, card)
    others, one = entry.times - 1 if own else 0, seconds(d.at.town, card)
    if until is None or others and one is None:
        return None
    return until - now + others * (one or 0)


def load_fill(d: Desk, card: Card) -> Segment | None:
    """The part of the load that is done, at the pace of now, QUANTITY_SCALE to a whole one. None while nothing lies there."""
    left = lies(d.at.town.economy.stores, card)
    if not left:
        return _handed_fill(d, card)
    if not card.standing:
        return None
    whole = price(card)[card.standing.takes[0][0]]
    done, part = max(0, whole - left), Fraction(QUANTITY_SCALE, whole)
    return Segment(d.at.town.economy.time, int(done * part), int(_pace(d, card) * part * RATE_SCALE))


def _handed_fill(d: Desk, card: Card) -> Segment | None:
    """Of a load that came over the hand-over: its round of the opening, from when that began to when it was to end."""
    was = handed_over(d.at.town.economy.cards, d.catalogue, card)
    if was is None or was.ends is None or was.work is None:
        return None
    now, whole = d.at.town.economy.time, was.ends - was.work.start
    done = min(max(0, now - was.work.start), whole)
    return Segment(now, done * QUANTITY_SCALE // whole, QUANTITY_SCALE // whole)


def _pace(d: Desk, card: Card) -> Fraction:
    return -d.at.table.rates.get(count_of(card), Fraction(0))
