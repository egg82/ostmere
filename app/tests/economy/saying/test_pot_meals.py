"""`pot_meals_day`: what the pot's own cards make in a whole day, the plain pot and those that come after it."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PLAYER, StretchId
from ashfall_app.design.saying.sums import NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from ashfall_app.economy.state import CardShare, CardState, Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.api import new_save
from tests.economy.saying.asking import said, stocked
from tests.economy.towns import facts_of, holding

FACTS: dict[Name, Value] = {(Fact.OPENED, "i-1"): True, (Fact.STAGE, "clay_hearth"): 1, (Fact.STAGE, "cook_pot"): 1,
                            (Fact.STATE, "season"): "still"}
STEWED: dict[Name, Value] = {**FACTS, (Fact.OPENED, "i-7"): True, (Fact.STATE, "o_kitchen"): "stewpot"}
RACKS: dict[Name, Value] = {(Fact.OPENED, "ii-1"): True, (Fact.STATE, "edith_is"): "town", (Fact.STATE, "edith_at"): "racks"}
"""Six meals a day that no card of the pot makes."""


def town(made: Catalogue, card: str, told: dict[Name, Value]) -> TownNumbers:
    mix = Mix(MixId("own"), "own", (CardShare(CardId(card), 10_000),))
    economy = replace(holding(roots=900, meat=900), mixes=(mix,), days={PLAYER: Day(mix.id)})
    return TownNumbers(economy, made, facts_of(made, told))


def pot(town: TownNumbers) -> Fraction:
    got = town(Ref("game", ("pot_meals_day",), "game:pot_meals_day"))
    assert isinstance(got, Fraction)
    return got


def all_meals(town: TownNumbers) -> Fraction:
    got = town(Ref("game", ("meals_made_day",), "game:meals_made_day"))
    assert isinstance(got, Fraction)
    return got


@pytest.mark.parametrize(("card", "told"), [("cook_pot", FACTS), ("pot_stew", STEWED)])
def test_the_pots_day_is_what_the_card_on_the_pot_makes_and_no_other_meals(
        made: Catalogue, card: str, told: dict[Name, Value]) -> None:
    alone, beside = town(made, card, told), town(made, card, {**told, **RACKS})
    assert pot(alone) == all_meals(alone) > 0
    assert pot(beside) == all_meals(beside) - 6 > 0


def test_a_pot_that_makes_nothing_has_no_day_to_say(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        pot(town(made, "cook_pot", {(Fact.OPENED, "i-1"): True, (Fact.STATE, "season"): "still"}))


@pytest.mark.parametrize("line", ["table_forms.11", "card_hoard_told", "card_far_table_grown", "far_settled.4.v3"])
def test_the_lines_say_their_part_of_the_pots_day_once_somebody_is_on_the_pot(made: Catalogue, line: str) -> None:
    save = stocked(new_save(made, 7, 20 * 3600), roots=900, meat=900)
    mix = Mix(MixId("own"), "own", (CardShare(CardId("cook_pot"), 10_000),))
    cards = {**save.economy.cards, CardId("clay_hearth"): CardState(stage=1), CardId("cook_pot"): CardState(stage=1)}
    economy = replace(save.economy, mixes=(mix,), days={PLAYER: Day(mix.id)}, cards=cards)
    opened = save.story.opened | {StretchId(s) for s in ("i-1", "iii-7", "iii-9")}
    assert "[?]" not in said(replace(save, economy=economy, story=replace(save.story, opened=opened)), made, line)
