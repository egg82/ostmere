"""EN73 on the real catalogue: what the lines of the lamp oil say of the store, each worked from iv-5's and iv-7's rates by hand.
Open, the mine burns 4 a night and shut 1.5; the hall 3, the reading room 2, the causeway 3, the walks 1 and the watch 2: 15 or 12.5."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.saying.sums import NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from tests.economy.towns import facts_of, holding

FOG: dict[Name, Value] = {(Fact.OPENED, "iv-5"): True, (Fact.SEEN, "fog_turn"): True, (Fact.STATE, "season"): "clear", (Fact.STATE, "night_face"): "open",
                          (Fact.STATE, "old_oil"): "keep", (Fact.STATE, "jars"): 0}


def said(made: Catalogue, name: str, told: dict[Name, Value], **stores: int) -> object:
    ask = TownNumbers(holding(**stores), made, facts_of(made, FOG | told))
    return ask(Ref("game", (name,), f"game:{name}"))


@pytest.mark.parametrize(("oil", "open_", "shut"), [(75, 5, 6), (60, 4, 4), (0, 0, 0)])
def test_the_store_is_reckoned_with_every_face_open_and_with_one_shut_however_the_face_is_set(
        made: Catalogue, oil: int, open_: int, shut: int) -> None:
    for face in ("open", "shut"):
        told: dict[Name, Value] = {(Fact.STATE, "night_face"): face}
        assert said(made, "store_nights", told, lamp_nights=oil) == open_
        assert said(made, "store_nights_one_face", told, lamp_nights=oil) == shut


@pytest.mark.parametrize(("oil", "without", "burning"), [(75, 5, 6), (0, 0, 0)])
def test_old_oil_takes_the_causeway_and_the_walks_off_the_store(made: Catalogue, oil: int, without: int, burning: int) -> None:
    """With old oil, 11 a night."""
    for choice in ("keep", "burn"):
        told: dict[Name, Value] = {(Fact.STATE, "old_oil"): choice, (Fact.STATE, "jars"): 8}
        assert said(made, "store_nights_no_old_oil", told, lamp_nights=oil) == without
        assert said(made, "store_nights_old_oil", told, lamp_nights=oil) == burning


def test_the_nights_are_a_number(made: Catalogue) -> None:
    assert isinstance(said(made, "store_nights", {}, lamp_nights=75), Fraction)


@pytest.mark.parametrize(("reserve", "says"), [(105, 105), (0, 0)])
def test_the_reserve_is_what_its_own_store_holds(made: Catalogue, reserve: int, says: int) -> None:
    assert said(made, "reserve_lamp_nights", {}, lamp_nights=75, reserve_oil=reserve) == says


@pytest.mark.parametrize(("face", "eyes", "burns"), [("open", "stay", Fraction(5)), ("shut", "stay", Fraction(5, 2)),
                                                     ("open", "dark", Fraction(4))])
def test_the_mine_burns_its_faces_lamps_and_ralphs_own(made: Catalogue, face: str, eyes: str, burns: Fraction) -> None:
    """iv-7's r_ralph_lamp, 1, beside iv-5's 4 or 1.5. In the dark only the face's do."""
    told: dict[Name, Value] = {(Fact.OPENED, "iv-7"): True, (Fact.SEEN, "ralph_offer"): True, (Fact.STATE, "night_face"): face,
                               (Fact.STATE, "ralph_eyes"): eyes}
    assert said(made, "mine_lamp_oil", told, lamp_nights=75) == burns


@pytest.mark.parametrize(("home", "season", "nights"), [(8, "still", 26), (8, "clear", 40), (21, "drift", 7), (24, "clear", 0)])
def test_the_jars_that_burned_with_the_row_are_counted_in_nights(made: Catalogue, home: int, season: str, nights: int) -> None:
    """Of the row's 24, at 10 lamp-nights a jar, at 6 a night in a Still and 4 out of one."""
    told: dict[Name, Value] = {(Fact.STATE, "row_is"): "broken", (Fact.STATE, "jars"): home, (Fact.STATE, "season"): season}
    assert said(made, "jars_burned_nights", told) == nights


@pytest.mark.parametrize("row", ["shut", "lifted"])
def test_no_jar_is_burned_while_the_row_has_not(made: Catalogue, row: str) -> None:
    with pytest.raises(NoNumber):
        said(made, "jars_burned_nights", {(Fact.STATE, "row_is"): row})
