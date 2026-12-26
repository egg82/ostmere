"""EN73 on the real catalogue: what the lines of the lamp oil say of the store, each worked from iv-5's and iv-7's rates by hand.
Open, the mine burns 4 a night and shut 1.5; the hall 3, the reading room 2, the causeway 3, the walks 1 and the watch 2: 15 or 12.5."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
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
