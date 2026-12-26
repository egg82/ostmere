"""The `game:` names that count from what the story has set down: a day it keeps, a figure on one of its sheets."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import EffectId
from ...design.saying.sums import NoNumber
from ...engine.core.ids import AnswerId, OfferId
from .asked import TownAsked, amount


def _days_baldwin_came(town: TownAsked) -> Fraction:
    """Today is counted."""
    days = town.facts.value((Fact.DAYS, "walk_in"))
    if not isinstance(days, int):
        raise NoNumber("nobody has walked in")
    return Fraction(days + 1)


def _far_table_give(town: TownAsked) -> Fraction:
    """To the nearest ten."""
    answers = town.catalogue.questions[OfferId("o_far_table")].answers
    gift = next(a for a in answers if a.id == AnswerId("broken")).gives[0].amount
    return Fraction((gift + 5) // 10 * 10)


STORY_NAMES: Mapping[str, Callable[[TownAsked], Fraction]] = {
    "days_baldwin_came": _days_baldwin_came,
    "days_run_west": lambda town: amount(town.catalogue.effects[EffectId("iii-8/r_william_days")]),
    "far_table_give": _far_table_give,
}
