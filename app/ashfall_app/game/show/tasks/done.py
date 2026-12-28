"""What is done of a card's bar and how fast it goes on. The page draws from this alone."""
from dataclasses import replace

from ....design.cards import Card
from ....economy.cards import DAY, paces, work_of
from ....economy.hands.by_share import by_share
from ....economy.hands.line_runs import bar_now, full_at, length, rate_of, run_now
from ....economy.hands.times import bar_shown, round_now, round_on
from ....economy.stages import own_days, runs_by_tap
from ....economy.state import CardState
from ....engine.core.units import RATE_SCALE
from ...views.choices import CardView, Progress
from ..desk import Desk
from ..head.over import hands_leave


def turn_of(d: Desk, card: Card, state: CardState, ready: int | None) -> tuple[Progress, int] | None:
    """What the mix has done of the round it is on, and when that ends: of a line, or of a card that a share began (ruling 454)."""
    if not d.first_day and not runs_by_tap(card):
        return None
    town = d.at.town
    if (now := bar_now(town.economy)) and now.card == card.id:   # a rule's run of a line, which no entry counts
        ends = full_at(town, d.at.table.each)
        return None if ends is None else _cut(d, card, _line(d, card, now.done, length(town, now)), ends)
    if state.work is not None and not state.tapped and ready is not None and by_share(town, card):
        return _by_hands(d, card, state.work.start_value), ready
    if (on := round_now(town, d.at.table.each, card)) is None or (round_ := round_on(town, d.at.table.each, card)) is None:
        return None
    return _cut(d, card, _line(d, card, *round_), on[1])


def _cut(d: Desk, card: Card, bar: Progress, ends: int) -> tuple[Progress, int]:
    """A round that the hands leave before its bar is full ends as they do, and its bar is full then."""
    leave = hands_leave(d, card)
    if leave is None or leave >= ends:
        return bar, ends
    return replace(bar, whole_ms=min(bar.whole_ms, bar.done_ms + bar.gain_ms * (leave - bar.since))), leave


def progress(d: Desk, card: Card, state: CardState, turn: tuple[Progress, int] | None) -> Progress | None:
    town = d.at.town
    if turn:
        return turn[0]
    if state.ends is not None:   # it passes by the clock
        lasts = int(own_days(card, d.facts) * DAY) if state.whole_day else bar_shown(town, d.at.table.each, card)
        return _passing(d, state.ends, lasts) if lasts else None
    if state.work is not None:
        return _by_hands(d, card, state.work.start_value)
    if (now := run_now(town.economy)) and now.card == card.id:
        return _line(d, card, now.done, length(town, now))
    return None


def by_days(d: Desk, card: Card, state: CardState, made: CardView) -> CardView:
    """A stage that has the whole day has no hand-hours: its length is the time of it."""
    if not state.whole_day or state.ends is None:
        return made
    return replace(made, work=int(own_days(card, d.facts) * DAY), all_day=True)


def _passing(d: Desk, ends: int, lasts: int) -> Progress:
    now = d.save.economy.time
    return Progress(now, max(0, lasts - (ends - now)) * RATE_SCALE, RATE_SCALE, lasts * RATE_SCALE)


def _by_hands(d: Desk, card: Card, done: int) -> Progress:
    """A stage that is worked, at the pace of all who are on it now. With nobody on it, it stands."""
    rate = paces(d.at.town, d.at.table.hands).get(card.id)
    whole = work_of(d.at.town, card)
    return Progress(d.save.economy.time, min(done, whole), round(rate[0] * RATE_SCALE) if rate else 0, whole)


def _line(d: Desk, card: Card, done: int, whole: int) -> Progress:
    """A round of a line, which the player's hands alone do."""
    return Progress(d.save.economy.time, done, round(rate_of(d.at.town, d.at.table.each, card.id) * RATE_SCALE), whole)
