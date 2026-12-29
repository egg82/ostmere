"""A need's `times` with `cuts` multiplies those rates, needs or takes from a store, and nothing else (795, 796)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import EffectId, StretchId
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.fires import fired
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.stores import Town, amounts, uses
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of as save_facts
from ashfall_app.game.known import Seam
from ashfall_app.game.api import new_save
from tests.economy.small import Played, there, through
from tests.economy.towns import facts_of, holding, past

HOUR = 3_600
THIRD = Fraction(2, 3)
type Facts = Mapping[Name, Value]
YARD: Facts = {(Fact.OPENED, "iii-1"): True, (Fact.STATE, "colony_way"): "lit"}
OPEN: Facts = {(Fact.OPENED, stretch): True for stretch in ("i-1", "iii-1", "iii-2", "iii-6", "iv-5")}
PANES: Facts = {**YARD, (Fact.DONE, "yard_panes"): True}
LAMPS = ("iii-1/r_fat_galleries", "iii-6/r_room_lamps", "iv-5/r_oil_mine", "iv-5/r_oil_mine_shut", "iv-5/r_oil_reading")


def town(made: Catalogue, facts: Facts, economy: Economy) -> Town:
    return Loop(economy, made, facts_of(made, facts)).now().town


def moved(made: Catalogue, rate: str, *done: str, **states: str) -> list[Fraction]:
    facts: Facts = {**OPEN, **{(Fact.DONE, card): True for card in done}, **{(Fact.STATE, s): v for s, v in states.items()}}
    return [n for _, n in amounts(town(made, facts, holding(fat=30, lamp_nights=30)), made.effects[EffectId(rate)])]


@pytest.mark.parametrize(("done", "states", "by"), [
    ((), {}, Fraction(1)), (("lamp_glass",), {}, THIRD), (("lamp_glass",), {"o_hand": "lamp"}, Fraction(1, 2))])
def test_the_glass_cuts_the_lamps_by_the_hour_and_the_ones_that_take_over(made: Catalogue, done: tuple[str, ...], states: dict[str, str],
                                                                          by: Fraction) -> None:
    assert [moved(made, rate, *done, **states) for rate in LAMPS] == [[-n * by] for n in (1, 8, 4, Fraction(3, 2), 2)]


@pytest.mark.parametrize(("done", "rate", "takes"), [
    ((), "iii-2/r_cage_first", 12), (("yard_panes",), "iii-2/r_cage_first", 8), (("yard_panes",), "iii-1/r_colony_fat", 8),
    (("yard_panes",), "iii-1/r_fat_galleries", 1), (("lamp_glass",), "iii-1/r_colony_fat", 12)])
def test_a_rate_is_cut_only_by_what_names_it(made: Catalogue, done: tuple[str, ...], rate: str, takes: int) -> None:
    assert moved(made, rate, *done) == [-takes]


def test_the_line_and_the_store_s_rate_say_one_number(made: Catalogue) -> None:
    """A save that had the panes built before they did anything."""
    save = new_save(made, 7, 20 * HOUR)
    save = replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iii-1")}))
    built = replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("yard_panes"): CardState(stage=1)}))
    said: list[object] = []
    for one in (save, built):
        facts = save_facts(one, made, Seam())
        assert isinstance(facts, KeptFacts)
        said.append(numbers(one, made, Seam())(facts)(Ref("rate", ("iii-1", "r_colony_fat"), "rate:iii-1/r_colony_fat")))
    assert said == [-12, -8]
    night = town(made, PANES, holding(18 * HOUR, fat=30))
    row, = (u for u in uses(night, ()) if u.source == EffectId("iii-1/r_colony_fat"))
    assert row.takes == ((StoreId("fat"), Fraction(8, 12)),)


def test_the_one_night_of_the_cage_takes_the_cut_number(made: Catalogue) -> None:
    facts: Facts = {**PANES, (Fact.OPENED, "iii-2"): True, (Fact.DONE, "cage_gate"): True, (Fact.STATE, "colony_way"): "dark"}
    assert there(fired(town(made, facts, holding(fat=30))), "fat") == 22


def burned(made: Catalogue, built_at: int, stops: tuple[int, ...]) -> Fraction:
    """Fat gone over one night, with the panes finished at `built_at`."""
    economy, given = past(holding(12 * HOUR, fat=30)), YARD
    for stop in sorted({*stops, min(built_at, 24 * HOUR), 24 * HOUR}):
        loop = through(Played(economy, made, given), stop)
        economy, given = loop.economy, PANES if stop >= built_at else loop.given
    return 30 - there(economy, "fat")


@pytest.mark.parametrize(("built_at", "gone"), [(12, 8), (15, 9), (30, 12)])
def test_panes_built_midway_through_a_night_count_from_then(made: Catalogue, built_at: int, gone: int) -> None:
    whole = burned(made, built_at * HOUR, ())
    stepped = burned(made, built_at * HOUR, tuple(range(13 * HOUR, 24 * HOUR, 2_500)))
    assert abs(whole - gone) < Fraction(1, 100) and abs(stepped - whole) < Fraction(1, 100)


def test_the_glass_still_counts_after_the_later_rates_take_over(made: Catalogue) -> None:
    glass: Facts = {**OPEN, (Fact.DONE, "lamp_glass"): True, (Fact.DONE, "first_face"): True, (Fact.STATE, "night_face"): "open"}
    rows: list[dict[str, Fraction]] = []
    for facts in (glass, {**glass, (Fact.SEEN, "fog_turn"): True}):
        burning = uses(town(made, facts, holding(18 * HOUR, fat=30, lamp_nights=30)), ())
        rows.append({str(u.source): u.takes[0][1] for u in burning if u.source in (LAMPS[0], LAMPS[2])})
    assert rows == [{LAMPS[0]: THIRD}, {LAMPS[2]: Fraction(8, 3) / 12}]
