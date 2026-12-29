"""EN73 on the real catalogue: what the lines of the first two acts say of the town and its calendar, one save for each number."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import StretchId
from ashfall_app.design.saying.sums import NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers, spoken
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Season


def says(save: Save, made: Catalogue, line: str) -> str:
    return spoken(save, made, next(x for each in made.lines.values() for x in each if x.id == line), Seam())


def in_season(made: Catalogue, season: str, left: int | None) -> Save:
    save = story.with_states(new_save(made, 7, 20 * 3600), season=season)
    clock = replace(save.story.season, phase=Season.COUNTING, ends_dawn=None if left is None else save.calendar.days + left)
    return replace(save, story=replace(save.story, season=clock))


def test_en73_what_a_day_eats_and_what_a_day_makes_are_the_towns_own(made: Catalogue) -> None:
    save = story.with_states(new_save(made, 7, 20 * 3600), nets_way="nets")
    save = replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iii-6")}))
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("cook_pot"): CardState(stage=1)}))
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    eating = ask(Ref("people", ("eating",), "people:eating"))
    assert not isinstance(eating, str) and eating > 1
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("meals_eaten_day", "meals_made_day")] == [6 * eating, 24]
    assert "[?]" not in says(save, made, "barley_ask.2")


def test_en73_the_days_until_the_clear_ends_are_the_seasons_own_count(made: Catalogue) -> None:
    assert "which is 6 days from now" in says(in_season(made, "clear", 6), made, "card_mortar_daub")


@pytest.mark.parametrize(("season", "left"), [("still", 6), ("clear", None)])
def test_en73_no_days_are_said_of_a_clear_that_isnt_counted(made: Catalogue, season: str, left: int | None) -> None:
    save = in_season(made, season, left)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    with pytest.raises(NoNumber, match="nothing counts it"):
        numbers(save, made, Seam())(facts)(Ref("game", ("days_to_clear_end",), "game:days_to_clear_end"))


@pytest.mark.parametrize(("stage", "answered", "says_it"), [
    *((n, {}, "24 long poles and 480 cord") for n in range(4)), *((n, {"wood_from": "floor", "rope_from": "loft"}, "12 long poles and 240 cord") for n in range(4))])
def test_en73_a_whole_price_is_every_stages_own_and_the_same_at_each(made: Catalogue, stage: int, answered: dict[str, str], says_it: str) -> None:
    save = story.with_states(new_save(made, 7, 20 * 3600), **answered)
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("lift"): CardState(stage=stage)}))
    assert says_it in says(save, made, "lift_text.3.2")
