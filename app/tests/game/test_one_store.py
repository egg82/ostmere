"""An old save's ward-stones, kept as a state, go into the one store as it is read (EN162)."""
from typing import Any

from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.versions import defaulted


def doc(states: dict[str, Any], tallies: dict[str, int], cards: dict[str, Any], stores: dict[str, Any]) -> dict[str, Any]:
    return {"story": {"states": states}, "economy": {"time": 50, "tallies": tallies, "cards": cards, "stores": stores}}


def once_in(document: Any) -> Any:
    """The document as the save reads it, untyped."""
    return defaulted(document)


def stones(document: dict[str, Any]) -> int:
    return document["economy"]["stores"]["ward_stones"]["start_value"] // QUANTITY_SCALE


def test_the_stones_of_the_state_go_in_once_less_those_spent() -> None:
    door = {"ward_stones": {"start": 0, "start_value": QUANTITY_SCALE, "rate": 0, "limit": None}}
    old = doc({"ward_stones": 3, "deep_loads": 4}, {"lodge:stones_spent": 5, "lodge:uncounted": 1}, {}, door)
    once = once_in(old)
    assert stones(once) == 0 + 1 + 3 - 5 + 4, "four loads go in here too, so that what is spent comes off all of them"
    assert "ward_stones" not in once["story"]["states"]
    assert once["economy"]["tallies"] == {"deep:stored": 4}
    assert once_in(once) == once


def test_a_save_that_stripped_the_stacks_has_their_loads_already() -> None:
    old = doc({"ward_stones": 1, "deep_loads": 24}, {}, {"deep_strip": {"stage": 1}}, {})
    assert stones(once_in(old)) == 1


def test_a_save_with_nothing_of_it_is_left_as_it_is() -> None:
    old = doc({}, {}, {}, {})
    assert once_in(old)["economy"]["stores"] == {}
