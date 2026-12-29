"""The working at the post (761), before the lists: the whole need saves all the post's fire's charwood and the lesser need
half. What is given of it for nothing comes off what is left, and never below none. `fed_post` says what it reaches."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.working.chain import rates_of
from tests.economy.small import DAY, begun, there, through
from tests.economy.towns import holding

SAVED, GIVEN = "iii-4/r_at_post", "ii-4/r_hers_fire"
BURNS = ("ii-6/r_post_burns", "ii-6/r_post_frost")
"""24 a day, and 48 while the Clear lasts."""
STANDS: dict[Name, Value] = {**{(Fact.OPENED, s): True for s in ("ii-4", "ii-6", "iii-4")}, (Fact.SEEN, "post_stands"): True,
                             (Fact.SEEN, "working_stands"): True, (Fact.STATE, "anchor_at"): "post",
                             (Fact.STATE, "burner_terms"): "hers"}
STILL: dict[Name, Value] = {**STANDS, (Fact.STATE, "season"): "still"}
CLEAR: dict[Name, Value] = {**STANDS, (Fact.STATE, "season"): "clear"}
"""With no feed paid for, the working reaches only the lesser need."""
NOTHING: dict[Name, Value] = {**CLEAR, (Fact.STATE, "seam"): "held"}


def burnt(made: Catalogue, facts: dict[Name, Value], names: tuple[str, ...] = (SAVED,), steps: int = 1) -> int:
    """What a day takes out of a store of 100 charwood."""
    effects = {e.id: e for e in (made.effects[EffectId(n)] for n in (*BURNS, *names))}
    effects |= {e.id: e for e in rates_of(made).read}  # what the working gives and needs, which `fed_post` is worked out from
    loop = begun(holding(charwood=100), replace(made, effects=effects, cards={}, people={}), facts)
    for n in range(1, steps + 1):
        through(loop, DAY * n // steps)
    return int(100 - there(loop.economy, "charwood"))


@pytest.mark.parametrize("steps", [1, 24])
def test_the_whole_need_saves_all_and_the_lesser_half(made: Catalogue, steps: int) -> None:
    assert burnt(made, STILL, (), steps) == 24 and burnt(made, STILL, steps=steps) == 0
    assert burnt(made, CLEAR, (), steps) == 48 and burnt(made, CLEAR, steps=steps) == 24
    assert burnt(made, NOTHING, steps=steps) == 48


def test_what_is_given_comes_off_what_is_left_and_never_below_none(made: Catalogue) -> None:
    assert burnt(made, CLEAR, (GIVEN,)) == 24, "48, and 24 given"
    assert burnt(made, CLEAR, (SAVED, GIVEN)) == 0
    assert burnt(made, STILL, (SAVED, GIVEN)) == 0


def test_the_lists_end_it(made: Catalogue) -> None:
    assert burnt(made, {**STILL, (Fact.STATE, "lists_on"): True}) == 24
