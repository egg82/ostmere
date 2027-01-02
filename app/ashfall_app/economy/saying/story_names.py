"""The `game:` names that count from what the story has set down: a day it keeps, a figure or a name on one of its sheets."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Atom, Fact
from ...design.ids import EffectId
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import listed
from ...engine.core.ids import AnswerId, OfferId
from ..hands.pace import whole_scribes
from ..placing.scribes import clerks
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


def _wards_paid(town: TownAsked) -> str:
    """The season's bill's lines that ui-words has a `laid_` word for, each paid for while its flag stands."""
    words = town.catalogue.called
    paid = [words[row] for line in sorted(town.catalogue.bill, key=lambda b: b.order)
            if (row := f"state:laid_{line.id}") in words and town.facts.holds(Atom(Fact.STATE, str(line.id)))]
    if not paid:
        raise NoNumber("no ward laid")
    return listed(paid)


def _scribes_free(town: TownAsked) -> Answer:
    """A clerk who can't write sits beside nobody."""
    return Fraction(max(0, len(whole_scribes(town.at.town)) - sum(n > 0 for n in clerks(town.at.town))))


STORY_NAMES: Mapping[str, Callable[[TownAsked], Answer]] = {
    "scribes_whole": lambda town: Fraction(len(whole_scribes(town.at.town))), "scribes_free": _scribes_free,
    "days_baldwin_came": _days_baldwin_came,
    "days_run_west": lambda town: amount(town.catalogue.effects[EffectId("iii-8/r_william_days")]),
    "far_table_give": _far_table_give,
    "wards_paid": _wards_paid,
}
