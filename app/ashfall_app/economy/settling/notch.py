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
from ..cardlife.stage_steps import notch, steps
from ..cards import state_of, work_of
from ..answered import credit, take_off
from ..hands.days import begun
from ..stages import started_once, takes_hands, under_way
from ..state import Day, Economy
from ..stores import Town
from .spans import reaches

HOUR = 3600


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
    return notch(whole, count, state.work.start_value if state.work else state.given)


def mark_after(town: Town, card: Card, done: int) -> int | None:
    """The first end of a step past what is done, however near: wherever it is asked from on the way there, it is the same one."""
    if (count := steps_of(town, card)) is None:
        return None
    step = Fraction(whole := work_of(town, card), count)
    return min(whole, math.ceil(step * (done // step + 1)))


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
    n = begun(economy.orders.queue, card.id)
    economy = credit(economy, card.id) if n is None else take_off(economy, n)
    return replace(economy, cards=cards, days={**economy.days, PLAYER: replace(day, tap=None, step=None)})
