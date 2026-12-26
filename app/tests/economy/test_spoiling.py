"""What spoils at a dawn (answer 317): of what the night's use left, before what the night brought."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Name, Op, Value
from ashfall_app.design.effects import Do, Effect, On, Per
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.steps import dawn
from tests.economy.small import DAY, OPEN, rate, small, there
from tests.economy.nights.test_nights import a_day
from tests.economy.towns import facts_of, holding

STILL = Atom(Fact.STATE, "season", Op.IS, "still")
FILM = Atom(Fact.STATE, "film")


def spoils(name: str, store: str, part: str, per: Per = Per.DAY) -> Effect:
    return rate(name, On.NEED, store, part, per, Do.SET, unit="fraction")


def test_the_nights_use_goes_first_and_what_it_brought_is_whole() -> None:
    made = small(rate("bait", On.NEED, "meat", 4, Per.NIGHT), rate("snares", On.STORE, "meat", 8, Per.NIGHT), spoils("film", "meat", "1/4"))
    assert a_day(made, OPEN, meat=24) == {"meat": 15 + 8}


def test_of_two_rates_on_one_food_the_larger_acts_and_on_two_foods_both() -> None:
    made = small(spoils("film", "meat", "1/4"), spoils("warm", "meat", "1/10"), spoils("damp", "roots", "1/2"))
    assert a_day(made, OPEN, meat=20, roots=20) == {"meat": 15, "roots": 10}


def test_what_takes_over_goes_before_the_larger() -> None:
    kept = replace(spoils("kept", "meat", "0"), takes_over=(EffectId("film"),))
    assert a_day(small(spoils("film", "meat", "1/4"), spoils("warm", "meat", "1/10"), kept), OPEN, meat=20) == {"meat": 18}


def dawns(made: Catalogue, store: str, *days: Mapping[Name, Value]) -> list[int]:
    """What is left after each dawn, from 32."""
    economy, out = holding(**{store: 32}), list[int]()
    for n, facts in enumerate(days, 1):
        economy = dawn(replace(economy, time=n * DAY), made, facts_of(made, facts), frozenset(), 1).economy
        out.append(int(there(economy, store)))
    return out


def in_season(name: str, film: bool = False) -> dict[Name, Value]:
    return {**OPEN, (Fact.STATE, "season"): name, (Fact.STATE, "film"): film}


def test_a_seasons_spoiling_acts_once_a_season_with_or_without_another() -> None:
    made = small(replace(spoils("site", "meals", "1/4", Per.SEASON), when=STILL), replace(spoils("film", "meals", "1/4"), when=FILM))
    still, film, drift = in_season("still"), in_season("still", True), in_season("drift")
    assert dawns(made, "meals", still, still) == [24, 24]
    assert dawns(made, "meals", film, still, still) == [24, 24, 24]
    assert dawns(made, "meals", drift, still, drift, still) == [32, 24, 24, 18]


def test_the_real_foods_spoil_each_at_its_own_rate(made: Catalogue) -> None:
    facts: dict[Name, Value] = {
        (Fact.OPENED, "ii-1"): True, (Fact.OPENED, "ii-4"): True, (Fact.OPENED, "ii-5"): True, (Fact.OPENED, "iii-1"): True,
        (Fact.SEEN, "I2"): True, (Fact.SEEN, "first_shift"): True, (Fact.STATE, "season"): "still", (Fact.STATE, "hall_down"): True,
        (Fact.STATE, "nest_way"): "empty", (Fact.STATE, "half_out"): True}
    left = a_day(made, facts, meals=20, meat=20, smoked_strips=20)
    assert left == {**left, "meals": 15, "meat": 17, "smoked_strips": 15}


SITE: dict[Name, Value] = {
    (Fact.OPENED, "ii-2"): True, (Fact.OPENED, "iii-1"): True, (Fact.STATE, "site"): "elk", (Fact.DONE, "post_elk"): True,
    (Fact.STATE, "season"): "still"}
"""The post on the site whose stores spoil, in the Still."""
FILM_AT_POST: dict[Name, Value] = {**SITE, (Fact.SEEN, "first_shift"): True, (Fact.SEEN, "post_stands"): True}
"""And the ash on its store too."""
DRIFT: dict[Name, Value] = {**SITE, (Fact.STATE, "season"): "drift"}


@pytest.mark.parametrize(("meals", "post", "days", "left"), [
    pytest.param(32, 32, (SITE, SITE, DRIFT, SITE), [24, 24, 24, 16], id="once a turn into the Still"),
    pytest.param(20, 32, (SITE,), [12], id="a quarter of the post's store, not of the town's"),
    pytest.param(5, 32, (SITE,), [0], id="as far as there are any"),
    pytest.param(32, 0, (SITE, SITE), [32, 32], id="no store yet"),
    pytest.param(64, 32, (FILM_AT_POST, SITE), [48, 48], id="both, side by side"),
    pytest.param(64, 32, (SITE, FILM_AT_POST, FILM_AT_POST), [56, 48, 40], id="the ash each day after")])
def test_the_posts_spoiling_comes_out_of_the_towns_meals(
        made: Catalogue, meals: int, post: int, days: tuple[dict[Name, Value], ...], left: list[int]) -> None:
    """EN161: the post's own store stays as it is."""
    economy, seen = holding(meals=meals, post_meals=post), list[tuple[int, int]]()
    for n, facts in enumerate(days, 1):
        economy = dawn(replace(economy, time=n * DAY), made, facts_of(made, facts), frozenset(), 1).economy
        seen.append((int(there(economy, "meals")), int(there(economy, "post_meals"))))
    assert seen == [(there_now, post) for there_now in left]
