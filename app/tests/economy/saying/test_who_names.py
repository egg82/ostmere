"""Who a line names (EN73), by what the save keeps of where each of them is."""
import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.saying.sums import Answer, NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam


def asked(made: Catalogue, name: str, **states: Value) -> Answer:
    save = story.with_states(new_save(made, 7, 20 * 3600), **states)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    return numbers(save, made, Seam())(facts)(Ref("game", (name,), f"game:{name}"))


def test_whoever_is_down_below_is_named(made: Catalogue) -> None:
    assert asked(made, "deep_down_name", deep_hurt_2="ralph") == "Ralph"
    with pytest.raises(NoNumber):
        asked(made, "deep_down_name")


@pytest.mark.parametrize(("there", "said"), [
    (("davy",), "Davy"), (("nest", "davy"), "Davy and Nest"), (("nest", "baldwin", "lettice", "davy"), "Davy, Lettice, Baldwin and Nest")])
def test_the_walkers_at_the_post_are_named_in_the_sheets_order(made: Catalogue, there: tuple[str, ...], said: str) -> None:
    assert asked(made, "post_dwellers", **{f"{who}_is": "post" for who in there}) == said


def test_no_walker_at_the_post_names_nobody(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        asked(made, "post_dwellers")
