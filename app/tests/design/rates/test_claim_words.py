"""Rulings 476 and 1035: a rate that takes part of the player's day, or hours of anybody's once, says so in words."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.hours import is_less

UNNAMED = {"ii-4/r_run_share", "iv-7/r_seat_stone", "iv-7/r_bind_cairn"}
"""Left without words on purpose."""


def takes_of_the_day(made: Catalogue) -> list[Effect]:
    """An answer's cost goes by its button (455), so only the sheets' own rates are here."""
    costs = {e.id for q in made.questions.values() for a in (*q.answers, *q.changes) for case in a.cost for e in case.value}
    return [e for e in made.effects.values() if e.on in (On.SHARE, On.HOURS) and (PersonTarget(PLAYER) in e.reaches or e.per is Per.ONCE)
            and is_less(e) and e.amount != 0 and e.id not in costs]


def test_a_rate_that_takes_part_of_a_day_has_words(made: Catalogue) -> None:
    takes = takes_of_the_day(made)
    assert len(takes) > len(UNNAMED)
    assert {e.id for e in takes if not e.claim_as} == UNNAMED
