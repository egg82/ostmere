"""Who a line names (EN73), by what the save keeps of where each of them is."""
from dataclasses import replace

import pytest
from tests.economy.saying.asking import asked as asked_of
from tests.economy.saying.asking import said
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PersonId
from ashfall_app.design.saying.sums import Answer, NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save


def asked(made: Catalogue, name: str, **states: Value) -> Answer:
    save = story.with_states(new_save(made, 7, 20 * 3600), **states)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    return numbers(save, made, Seam())(facts)(Ref("game", (name,), f"game:{name}"))


def test_whoever_is_down_below_is_named(made: Catalogue) -> None:
    assert asked(made, "deep_down_name", deep_hurt_2="ralph", again_hurt=True) == "Ralph"
    with pytest.raises(NoNumber):
        asked(made, "deep_down_name")


@pytest.mark.parametrize(("there", "said"), [
    (("davy",), "Davy"), (("nest", "davy"), "Davy and Nest"), (("nest", "baldwin", "lettice", "davy"), "Davy, Lettice, Baldwin and Nest")])
def test_the_walkers_at_the_post_are_named_in_the_sheets_order(made: Catalogue, there: tuple[str, ...], said: str) -> None:
    assert asked(made, "post_dwellers", **{f"{who}_is": "post" for who in there}) == said


def test_no_walker_at_the_post_names_nobody(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        asked(made, "post_dwellers")


def sent(made: Catalogue, **cards: str) -> Save:
    """Those cards done, each by the one who went."""
    save = new_save(made, 7, 20 * 3600)
    done = {CardId(card): CardState(stage=1, last_trip=Trip((PersonId(who),), (), 0, 1, {})) for card, who in cards.items()}
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, **done}))


@pytest.mark.parametrize(("cards", "went"), [
    ({"crack_1": "sybil"}, "Sybil"), ({"crack_1": "sybil", "crack_2": "hugh"}, "Hugh"), ({"crack_1": "sybil", "crack_3": "john"}, "John")])
def test_who_went_down_the_crack_is_whoever_went_on_the_last_trip(made: Catalogue, cards: dict[str, str], went: str) -> None:
    assert said(sent(made, **cards), made, "trip_home_1.1.v6").startswith(f"{went} has come home")


def test_nobody_is_named_before_anybody_went_down_the_crack(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        asked_of(sent(made), made, "crack_walker")
    assert said(sent(made), made, "trip_home_1.1.v6").startswith("[?] has come home")
