"""The step of a build that the player's hands are on: a tap, an entry of Next or a rule gives them to it as far as the next notch of its
bar (SC23). Everybody's hands bring that nearer, and the hands are free there."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId
from ...engine.core.units import RATE_SCALE
from ..cardlife.stage_steps import steps
from ..cards import state_of, work_of
from ..hands.days import begun, credited, one_off
from ..stages import started_once, takes_hands, under_way
from ..state import Day, Economy
from ..stores import Town
from .spans import reaches

HOUR = 3600
LEAST = Fraction(1, 10)
"""Under so much of a step left to a notch, the hands go on to the one after."""


def steps_of(town: Town, card: Card) -> int | None:
    """The steps of its stage, before it is begun too. None for a bar that a tap fills in one go: the opening's, a line's round, and an
    everyday one of an hour or less; and for one that no tap gives the hands."""
    if card.stretch == OPENING or card.standing or not takes_hands(card, town.facts) or not (work := work_of(town, card)):
        return None
    hours = Fraction(work, HOUR * RATE_SCALE)
    return steps(hours) if card.stages is not None or hours > 1 else None


def next_notch(town: Town, card: Card) -> int | None:
    """What is done of the stage where a tap of it now ends, in thousandths of a hand-second."""
    if (count := steps_of(town, card)) is None:
        return None
    whole, state = work_of(town, card), state_of(town.economy, card.id)
    step = Fraction(whole, count)
    done = state.work.start_value if state.work else state.given
    n = math.floor(done / step) + 1
    return min(whole, math.ceil(step * (n + (step * n - done < step * LEAST))))


def ends(economy: Economy, card: CardId) -> int | None:
    """Where the step ends that the hands are on, if they are on one of this card."""
    day = economy.days.get(PLAYER, Day(None))
    return day.step[1] if day.step and day.tap == day.step[0] == card else None


def ends_at(town: Town, paces: Mapping[CardId, tuple[Fraction, int]]) -> int | None:
    """When it is, at these paces."""
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    if tap is None or tap not in paces or (end := ends(town.economy, tap)) is None or not (work := state_of(town.economy, tap).work):
        return None
    return reaches(paces[tap][0], town.economy.time, end - work.start_value)


def stepped(town: Town) -> Economy:
    """Where the step ends is fixed as the hands go on the bar, and forgotten as they leave it. They leave at that notch, but for the last,
    which is the stage's own end."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    card = town.plan.catalogue.cards[day.tap] if day.tap is not None else None
    if card is None or not under_way(state := state_of(economy, card.id)):
        return replace(economy, days={**economy.days, PLAYER: replace(day, step=None)}) if day.step else economy
    if (end := ends(economy, card.id)) is None:
        notch = next_notch(town, card)
        step = None if notch is None else (card.id, notch)
        return economy if step == day.step else replace(economy, days={**economy.days, PLAYER: replace(day, step=step)})
    if state.work is None or not end <= state.work.start_value < work_of(town, card):
        return economy
    cards = economy.cards if started_once(card) else {**economy.cards, card.id: replace(state, tapped=False)}
    queue = economy.orders.queue
    n = begun(queue, card.id)
    queue = credited(queue, day, card.id) if n is None else one_off(queue, n)
    economy = replace(economy, orders=replace(economy.orders, queue=queue))
    return replace(economy, cards=cards, days={**economy.days, PLAYER: replace(day, tap=None, step=None)})
