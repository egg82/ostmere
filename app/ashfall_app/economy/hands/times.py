"""How often a card that repeats was done, and the round that the player's hands are on. One with a bar of its own counts its stages. A
line of the mix has none, so what the player's hands put in is kept, and a round is each whole bar of it, however the work was asked for."""
from collections.abc import Sequence

from ...design.cards import Again, Card
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER
from ...engine.core.segments import Segment
from ...engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ..cardlife.run_in import lasts
from ..cards import state_of
from ..settling.spans import moved, reaches
from ..shares import NONE, Line, Worker
from ..stages import runs_by_tap
from ..state import Economy
from ..stores import Town
from .line_runs import Each, bar_now, by_sheet, has_hands, hurried, left, length, put_in, rate_of, rest_of, running, seconds, whole
from .people import hands_now

WORKED = "worked:"
"""A tally by line that has a bar: thousandths of a hand-second that the player has put in, at the pace of its skill. For a line of a later
stretch, whose rounds may differ in length, what is in the round it is on, with two more tallies beside it."""
OF, TIMES = ":of", ":times"
"""How long the round is that `WORKED` counts, as it was when that began, and how many were done before it."""


def at_work(town: Town) -> tuple[Worker, ...]:
    return hurried(town, hands_now(town))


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
    return out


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
    where they have no hands on the line, and for a mix's while the line's round by hand is a short one: the two have no one length."""
    if lasts(town.economy.tallies, card) is not None and not has_hands(town.economy, card.id):
        return None
    if card.stretch == OPENING and (times_done(town.economy, card, town.facts) is None or running(town.economy) or bar_now(town.economy)):
        return None
    if (now := round_on(town, each, card)) is None:
        return None
    ends = reaches(rate_of(town, each, card.id), town.economy.time, now[1] - now[0])
    return None if ends is None else (seconds(town, card, now[0]), ends)


def bar_shown(town: Town, each: Each, card: Card) -> int:
    """The seconds of the round that hands are on, or else of the one that a tap would begin, which is what it says while that is a short one."""
    if lasts(town.economy.tallies, card) is None and (on := round_on(town, each, card)):
        return on[1] // RATE_SCALE
    return seconds(town, card, length(town, rest_of(town.economy, card.id)))


def times_done(economy: Economy, card: Card, facts: Facts) -> int | None:
    """None for a card that doesn't repeat by the player's own hand."""
    if runs_by_tap(card):
        return economy.tallies.get(WORKED + card.id + TIMES, 0) if card.standing else state_of(economy, card.id).stage
    if card.stages is not None or card.again is not Again.TAP:
        return None
    if card.standing is None:
        return state_of(economy, card.id).stage
    return economy.tallies.get(WORKED + card.id, 0) // bar if (bar := by_sheet(card, facts)) else None
