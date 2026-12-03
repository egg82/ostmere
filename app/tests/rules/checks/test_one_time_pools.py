"""A one-time pool (StoreEntry.one_time) is a store nothing refills (rules/checks/world/once_checks.py): the shipped ones
pass, and a pool something makes or fills twice fails the loader by name."""
import pytest

from ashfall_app.rules.checks.world.once_checks import check_one_time, check_one_time_stated
from ashfall_app.rules.schema import Opening


def _flagged(o: Opening, store: str) -> Opening:
    return o.model_copy(update={"stores": [s.model_copy(update={"one_time": True}) if s.id == store else s for s in o.stores]})


def test_the_shipped_one_time_pools_pass(shipped_opening: Opening) -> None:
    assert len([s for s in shipped_opening.stores if s.one_time]) >= 2, "no one-time pool found: the check is blind"
    check_one_time(shipped_opening)


@pytest.mark.parametrize("store, says", [("beams", "makes it"), ("wire", "4 fills")])
def test_a_store_that_is_refilled_fails_by_name(shipped_opening: Opening, store: str, says: str) -> None:
    with pytest.raises(ValueError, match=f"store {store}.*{says}"):
        check_one_time(_flagged(shipped_opening, store))


def _set(o: Opening, store: str, value: bool | None) -> Opening:
    return o.model_copy(update={"stores": [s.model_copy(update={"one_time": value}) if s.id == store else s for s in o.stores]})


def test_a_pool_that_does_not_say_one_time_fails_by_name(shipped_opening: Opening) -> None:
    check_one_time_stated(shipped_opening)
    with pytest.raises(ValueError, match="store ruin_beams.*one_time"):
        check_one_time_stated(_set(shipped_opening, "ruin_beams", None))


def test_a_store_a_card_makes_needs_no_statement(shipped_opening: Opening) -> None:
    assert any(s.one_time is None for s in shipped_opening.stores), "no unstated store found: the control is blind"
    check_one_time_stated(_set(shipped_opening, "beams", None))
