"""How often a card that repeats was done, and the round that the player's hands are on. One with a bar of its own counts its stages. A
line of the mix has none, so what the player's hands put in is kept, and a round is each whole bar of it, however the work was asked for."""
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import Again, Card
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId
from ...engine.core.segments import Segment
from ...engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ..cards import state_of, work_of
from ..limits.rooms import RULED
from ..needs.cures import idle_need
from ..settling.notch import next_notch
from ..settling.spans import moved, reaches
from ..skills.tops import faster
from ..shares import NONE, WHOLE, Line
from ..stages import runs_by_tap, takes_hands
from ..state import Day, Economy, QueuedRun
from ..stores import Town
from .line_runs import Each, bar_now, by_sheet, left, length, put_in, rate_of, rest_of, running, whole
from .pace import fit, skill_pace
from .people import Folk

WORKED = "worked:"
"""A tally by line that has a bar: thousandths of a hand-second that the player has put in, at the pace of its skill. For a line of a later
stretch, whose rounds may differ in length, what is in the round it is on, with two more tallies beside it."""
OF, TIMES = ":of", ":times"
"""How long the round is that `WORKED` counts, as it was when that began, and how many were done before it."""


def worked_at(town: Town, each: Each, to: int) -> dict[str, int]:
    out, tallies = dict[str, int](), town.economy.tallies
    for name in each.get(PLAYER, {}):
        card = town.plan.catalogue.cards[name]
        if not card.standing or not (bar := whole(town, card)) or not (more := put_in(town, each, name, to)):
            continue
        key = WORKED + name
        done = tallies.get(key, 0) + more
        if card.stretch != OPENING:
            of, times = tallies.get(key + OF, bar), tallies.get(key + TIMES, 0)
            if done >= of:
                rounds, done = divmod(done - of, bar)
                of, times = bar, times + 1 + rounds
            out |= {key + OF: of, key + TIMES: times}
        out[key] = done
        if RULED + name in tallies:
            out[RULED + name] = 1
    return out


def cut_rounds(town: Town) -> dict[str, int]:
    """A round of a job whose need is over counts as done, however much of it was put in (941)."""
    tallies = town.economy.tallies
    return {name: n for card in town.plan.standing if card.standing and card.standing.meets and tallies.get(WORKED + card.id) and idle_need(town, card)
            for name, n in ((WORKED + card.id, 0), (WORKED + card.id + TIMES, tallies.get(WORKED + card.id + TIMES, 0) + 1))}


THEIRS = "theirs:"
"""A tally by line that has a `WORKED` one: what others have made of its thing since the player's hands left it, less the whole ones."""


def theirs_at(town: Town, each: Each, lines: Sequence[Line], to: int) -> dict[str, int]:
    out, tallies = dict[str, int](), town.economy.tallies
    for card in town.plan.standing:
        if card.standing is None or not card.standing.makes:
            continue
        key, store = THEIRS + card.id, card.standing.makes[0][0]
        if rate_of(town, each, card.id) > 0:
            out[key] = 0
        elif WORKED + card.id in tallies:
            gets = sum((line.gets for line in lines if line.source == card.id and line.store == store), NONE)
            out[key] = (tallies.get(key, 0) + moved(gets, town.economy.time, to)) % QUANTITY_SCALE
    return out


def round_on(town: Town, each: Each, card: Card) -> tuple[int, int] | None:
    """What is done of the round of the line that the player's hands are on, and how long it is, in thousandths of a hand-second: of a
    tap's, or else of the mix's. None where they aren't on it."""
    if card.standing is None or rate_of(town, each, card.id) <= 0 or not (bar := whole(town, card)):
        return None
    now = running(town.economy)
    if run := now[1] if now else bar_now(town.economy):
        return (run.done, run.done + left(town, run)) if run.card == card.id else None
    done = town.economy.tallies.get(WORKED + card.id, 0)
    return (done % bar, bar) if card.stretch == OPENING else (done, town.economy.tallies.get(WORKED + card.id + OF, bar))


def fill_of(town: Town, each: Each, card: Card) -> Segment | None:
    """The same round as a bar that goes at the pace of now, QUANTITY_SCALE to a whole one."""
    if (now := round_on(town, each, card)) is None:
        return None
    done, bar = now
    rate = rate_of(town, each, card.id)
    return Segment(town.economy.time, done * QUANTITY_SCALE // bar, int(rate * RATE_SCALE * QUANTITY_SCALE / bar))


def round_now(town: Town, each: Each, card: Card) -> tuple[int, int] | None:
    """The hand-seconds done of the round that the player's mix is on, and when it ends; of a later stretch's line, of a tap's too. None
    where they have no hands on the line."""
    if card.stretch == OPENING and (times_done(town.economy, card, town.facts) is None or running(town.economy) or bar_now(town.economy)):
        return None
    if (now := round_on(town, each, card)) is None:
        return None
    ends = reaches(rate_of(town, each, card.id), town.economy.time, now[1] - now[0])
    return None if ends is None else (now[0] // RATE_SCALE, ends)


def bar_shown(town: Town, each: Each, card: Card) -> int:
    """The seconds of the round that hands are on, or else of the one that a tap would begin."""
    if on := round_on(town, each, card):
        return on[1] // RATE_SCALE
    return length(town, rest_of(town.economy, card.id)) // RATE_SCALE


@dataclass(frozen=True)
class Takes:
    """The seconds that a job takes the player alone."""

    tap: int | None
    """Of the next tap: to the end of its round, or to a build's next notch. None: the hands are on it."""
    rest: int | None
    """Of all that is left of a build's stage. None for a job whose round is one tap."""


def _by_tap(town: Town) -> Callable[[Card], Fraction]:
    """What a tap would give a card now, in hand-seconds a second. Nothing while the player can't work."""
    day = town.economy.days.get(PLAYER, Day(None))
    free = replace(town, economy=replace(town.economy, days={**town.economy.days, PLAYER: replace(day, tap=None, slowed=None, step=None)}))
    folk = Folk(free)
    able, claims = fit(free, PLAYER) * folk.quick(PLAYER), folk.claims_of(PLAYER)

    def pace(card: Card) -> Fraction:
        if PLAYER in folk.away:
            return NONE
        hands = able * (WHOLE - sum((part.of_day for part in claims if part.card != card.id), NONE)) * skill_pace(free, PLAYER, card)
        return hands * faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects, town.plan.paced)

    return pace


def _lasts(work: int, pace: Fraction) -> int:
    return math.ceil(Fraction(work, RATE_SCALE) / pace)


def run_takes(town: Town, entry: QueuedRun) -> int | None:
    """What is left of all the whole rounds of a run, in seconds at the pace a tap would have now. None while the player can't work."""
    card = town.plan.catalogue.cards[entry.card]
    pace = _by_tap(town)(card)
    return _lasts(left(town, entry) + (entry.times - 1) * whole(town, card), pace) if pace > 0 else None


def tap_takes(town: Town, cards: Iterable[Card]) -> Mapping[CardId, Takes]:
    """What a tap of each would take now, with what is done of it kept. Of none while the player can't work."""
    day = town.economy.days.get(PLAYER, Day(None))
    at_pace, out = _by_tap(town), dict[CardId, Takes]()
    for card in cards:
        if card.stretch == OPENING or not (runs_by_tap(card) or takes_hands(card, town.facts)):
            continue
        state, notch, done = state_of(town.economy, card.id), None, 0
        if card.standing:
            work = left(town, rest_of(town.economy, card.id))
        else:
            done = state.work.start_value if state.work else state.given
            work, notch = work_of(town, card) - done, next_notch(town, card)
        pace = at_pace(card)
        if work > 0 and pace > 0:
            out[card.id] = Takes(None if day.tap == card.id else _lasts(work if notch is None else notch - done, pace), None if notch is None else _lasts(work, pace))
    return out


def times_done(economy: Economy, card: Card, facts: Facts, taken: Iterable[Card] = ()) -> int | None:
    """None for a card that doesn't repeat by the player's own hand. With those of the cards whose place it took (SC24)."""
    if (own := _own_times(economy, card, facts)) is None:
        return None
    return own + sum(_own_times(economy, old, facts) or 0 for old in taken)


def _own_times(economy: Economy, card: Card, facts: Facts) -> int | None:
    if runs_by_tap(card):
        return economy.tallies.get(WORKED + card.id + TIMES, 0) if card.standing else state_of(economy, card.id).stage
    if card.stages is not None or card.again is not Again.TAP:
        return None
    if card.standing is None:
        return state_of(economy, card.id).stage
    return economy.tallies.get(WORKED + card.id, 0) // bar if (bar := by_sheet(card, facts)) else None
