"""The two cards at the smoking rack pass by themselves, and they teach cooking as on main (days/week_one, `skill` and `t_cook_*`)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.skills.tops import reach
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, SkillId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import advance
from ashfall_app.game.save import Save
from tests.design.opening.test_opening_is_mains import old
from tests.economy.small import HOUR
from tests.game.opening.player import begun, catalogue

COOKING, SMOKED = SkillId("cooking"), StoreId("smoked")
SMOKE = ("smoke_catch", "smoke_roots")


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return catalogue()[0]


def smoking(made: Catalogue, card: str, worked: int) -> Save:
    """The card has just been lit, by somebody with so many seconds of cooking behind them."""
    save = begun(made).save
    now, skill = save.economy, save.economy.skills[COOKING]
    there = {CardId("build_smoke_rack"): CardState(stage=1), CardId("smoke_catch"): CardState(stage=1),
             CardId(card): CardState(stage=1, work=Segment(now.time, 0, 0))}
    skills = {**now.skills, COOKING: replace(skill, old=1, work=Segment(now.time, worked, 0))}
    return replace(save, economy=replace(now, cards={**now.cards, **there}, skills=skills),
                   story=replace(save.story, seen={**save.story.seen, "t_smoke_roots": now.time}) if card == "smoke_roots" else save.story)


def ends(made: Catalogue, save: Save, card: str) -> list[int]:
    return [done.at - save.economy.time for done in advance(save, made, save.economy.time + 200).finished if done.card == card]


@pytest.mark.parametrize("card", SMOKE)
def test_it_teaches_for_as_long_as_it_runs(made: Catalogue, card: str) -> None:
    main = next(c for c in old("cards") if c["id"] == card)
    save = smoking(made, card, 0)
    after = advance(save, made, save.economy.time + 200).save.economy.skills[COOKING].work.start_value
    assert (main["skill"], ends(made, save, card), after) == ("cooking", [main["work_s"]], main["work_s"])


@pytest.mark.parametrize("card", SMOKE)
def test_each_level_from_the_third_makes_it_a_tenth_faster(made: Catalogue, card: str) -> None:
    skill, whole = begun(made).save.economy.skills[COOKING], 80
    marks = [int(Fraction(n, 18) * HOUR) for n in (6, 10, 20)]
    for level, mark in zip((2, 3, 4), marks, strict=True):
        assert reach(replace(skill, old=1, work=Segment(0, mark, 0)), made.effects).level == level
        takes = whole / Fraction(11, 10) ** (level - 2)
        assert ends(made, smoking(made, card, mark), card) == [-(-takes.numerator // takes.denominator)]


def test_a_level_reached_as_it_smokes_quickens_what_is_left(made: Catalogue) -> None:
    """40 s at the old pace, and the 40 s left a tenth faster."""
    assert ends(made, smoking(made, "smoke_catch", 2000 - 40), "smoke_catch") == [40 + 37]
