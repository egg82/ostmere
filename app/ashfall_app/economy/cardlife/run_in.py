"""The first rounds of a line that a tap gives the player's hands are short (863), where its whole round is under an hour (867). Each brings and takes what its whole piece does,
and the hands count for as many times more while they are on it, so nothing that is worked out by the hand-hour changes."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Facts
from ...design.evaluate import first
from ...design.ids import PLAYER
from ..stages import runs_by_tap
from ..state import Day, Economy

LASTS = (20, 45, 90, 180)
"""Seconds of each, from a job's first round by hand on."""
BY_HAND = "by_hand:"
"""A tally by job: how many of these are done. It stands still once all of them are."""


def lasts(tallies: Mapping[str, int], card: Card) -> int | None:
    """The seconds of the round by hand that the job is on or that comes next. None for one that is as long as its work: every everyday job
    that is no line, and a line of which an hour of hands makes no more than one thing. That is as the sheet has it, before any skill, so
    a level gained on the way changes nothing."""
    done = tallies.get(BY_HAND + card.id, 0)
    short = card.standing is not None and runs_by_tap(card) and card.standing.makes[0][1] > 1
    return LASTS[done] if short and done < len(LASTS) else None


def long(card: Card, facts: Facts) -> bool:
    """An everyday round of an hour or more (867): of a line, an hour of hands makes no more than one thing."""
    if not runs_by_tap(card):
        return False
    return card.standing.makes[0][1] <= 1 if card.standing else (first(card.work_hh, facts.holds) or 0) >= 1


STEPS = ((10, 6), (20, 12), (30, 24))
"""A step for each so many minutes of a stage's work, and no more than so many of them."""


def steps(work: Fraction) -> int:
    """The equal steps that a stage of so many hand-hours has, each a tap (SC23): one for each hour, or more where `STEPS` has more."""
    return max(math.ceil(work), *(min(math.ceil(work * 60 / minutes), most) for minutes, most in STEPS))


def one_more(economy: Economy, card: Card) -> Economy:
    """The job's round is done. It counts if the player's hands were on it by a tap."""
    if economy.days.get(PLAYER, Day(None)).tap != card.id or lasts(economy.tallies, card) is None:
        return economy
    name = BY_HAND + card.id
    return replace(economy, tallies={**economy.tallies, name: economy.tallies.get(name, 0) + 1})
