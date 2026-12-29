"""EN58, EN64: what a line names from a working's list and from the season's bill, said over the line itself."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.records import Line
from ashfall_app.game.api import new_save
from ashfall_app.game.calendar import since
from ashfall_app.story.lines import UNKNOWN, fill
from ashfall_app.story.reading import Working
from tests.economy.towns import Told
from tests.economy.saying.test_working_names import STILL, named, told


def said(made: Catalogue, facts: KeptFacts, line_id: str) -> str:
    """Filled over the town that `test_working_names` asks, so that the list is the sheet's own."""
    line: Line = next(x for each in made.lines.values() for x in each if x.id == line_id)
    save = new_save(made, 7, 20 * 3600)
    return fill(Working(save.story, made, facts, since(save.calendar), lambda of: lambda ref: named(made, of, ref.parts[0]), facts), line)


def of_states(**states: Value) -> KeptFacts:
    given: dict[Name, Value] = {(Fact.STATE, name): value for name, value in states.items()}
    return KeptFacts({}, {}, Told(given))


def on_list(made: Catalogue, *things: str) -> list[str]:
    return [made.called[f"state:on_list_{thing}"] for thing in things]


def test_what_goes_short_is_every_thing_that_gets_less_than_its_whole_need_in_the_lists_order(made: Catalogue) -> None:
    """A thin Still with no feed moves nine: the forge has its lesser need, the wall its whole one, and the floor is cold."""
    one, two = on_list(made, "forge", "floor")
    assert f": {one} and {two}." in said(made, told(made, "forge", "wall", "floor"), "card_hold_2_told")


def test_a_list_with_nothing_short_says_no_name(made: Catalogue) -> None:
    facts = told(made, "forge", "wall", more={"season": "still"})
    assert f": {on_list(made, 'wall')[0]}." in said(made, facts, "card_hold_2_told")
    assert UNKNOWN in said(made, told(made, "forge", more={"season": "still"}), "card_hold_2_told")


def test_the_sicks_thing_going_short_has_no_row_to_name_it(made: Catalogue) -> None:
    """A question for design (`on_list_sick`): the line says no word of the game's own in its place."""
    assert UNKNOWN in said(made, told(made, "forge", "wall", "floor", "stones"), "card_hold_2_told")


@pytest.mark.parametrize(("takes", "fifth", "row"), [("floor", "pans", "floor"), ("pans", "hides", "hides"),
                                                     ("watch", "camp_lamps", "camp_lamps"), ("watch", "gate_lamps", "gate_lamps")])
def test_what_would_get_less_is_the_states_one_name(made: Catalogue, takes: str, fifth: str, row: str) -> None:
    line = said(made, of_states(sixth_takes=takes, fifth_is=fifth, **STILL), "card_sixth_first")
    assert f", but {on_list(made, row)[0]} would get less" in line


@pytest.mark.parametrize(("laid", "wards"), [(("gate",), "{0}"), (("walk", "gate"), "{0} and {1}"), (("walk", "post", "gate"), "{0}, {1} and {2}")])
def test_the_wards_the_bill_paid_for_are_named_in_the_bills_order(made: Catalogue, laid: tuple[str, ...], wards: str) -> None:
    states: Mapping[str, Value] = {f"ward_{ward}": True for ward in laid}
    words = [made.called[f"state:laid_ward_{ward}"] for ward in ("gate", "post", "walk") if ward in laid]
    assert f": {wards.format(*words)}." in said(made, of_states(**states), "screen.wards_again")


@pytest.mark.parametrize("line_id", ["far_settled.9", "far_settled.9.v5"])
def test_the_counted_food_is_said_outright(made: Catalogue, line_id: str) -> None:
    assert UNKNOWN not in said(made, of_states(), line_id)
