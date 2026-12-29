"""One store of oil (836): an old save's `oil` goes into `eel_oil` as it is read, and the sheets name no other."""
from typing import Any

from ashfall_app.design.ids import BeatId
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.versions import defaulted
from tests.design.design_sheets import compiled


def held(amount: int) -> dict[str, Any]:
    return {"start": 0, "start_value": amount, "rate": 0, "limit": None}


def doc(stores: dict[str, Any], cards: dict[str, Any]) -> dict[str, Any]:
    return {"story": {"states": {}}, "economy": {"time": 50, "tallies": {}, "cards": cards, "stores": stores}}


def economy_once_in(document: dict[str, Any]) -> Any:
    """The economy as the save reads it, untyped."""
    once: Any = defaulted(document)
    assert defaulted(once) == once
    return once["economy"]


def test_the_oil_goes_in_on_top_of_the_eels_and_nothing_else_moves() -> None:
    economy = economy_once_in(doc({"eel_oil": held(7), "oil": held(24), "roots": held(3)}, {}))
    assert economy["stores"] == {"eel_oil": held(31), "roots": held(3)}


def test_oil_with_no_eel_oil_beside_it_is_renamed() -> None:
    assert economy_once_in(doc({"oil": held(6)}, {}))["stores"] == {"eel_oil": held(6)}


def test_oil_that_a_card_holds_goes_the_same_way() -> None:
    card = {"stage": 2, "pile": {"oil": 4, "eel_oil": 1}, "paid": {"oil": 4}}
    economy = economy_once_in(doc({}, {"ralph_oil": card}))
    assert economy["cards"]["ralph_oil"] == {"stage": 2, "pile": {"eel_oil": 5}, "paid": {"eel_oil": 4}}


def test_the_sheets_name_one_oil_and_two_scenes_after_the_ending_give_nights_of_light() -> None:
    made = compiled()
    assert dict(made.cards[CardId("ralph_oil")].inputs[0].value) == {StoreId("eel_oil"): 4}
    for scene in ("echo_davy", "davy_west_back"):
        assert [(m.store, m.amount, m.takes) for m in made.beats[BeatId(scene)].moves] == [(StoreId("lamp_nights"), 6, False)]
    assert "oil" not in made.shown_stores and "eel_oil" in made.shown_stores
