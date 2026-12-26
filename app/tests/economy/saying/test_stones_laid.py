"""The stones laid on the near bank's section: its 900 times the part of its days that has passed since the carrying began. The card
`needs` 2 days a section with a crew (450 a day) and 4 with whoever is idle (225), counted from the answer."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.saying.sums import Answer
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers, spoken
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since


def carried(made: Catalogue, by: str, days: int, laid: int = 0) -> Save:
    """`days` dawns after the answer, with `laid` sections done."""
    save = story.with_states(new_save(made, 7, 20 * 3600), bank_by=by, o_carriers=by)
    now = since(save.calendar)
    cards = {**save.economy.cards, CardId("bank_stones"): CardState(stage=laid)}
    told = {**save.story.since, "o_carriers": Since(now.dawn - days, now.visited)}
    return replace(save, story=replace(save.story, since=told), economy=replace(save.economy, cards=cards))


def asked(made: Catalogue, save: Save) -> Answer:
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    return numbers(save, made, Seam())(facts)(Ref("game", ("stones_laid_section",), "game:stones_laid_section"))


@pytest.mark.parametrize(("by", "days", "laid", "stones"), [
    ("crew", 0, 0, 0), ("crew", 1, 0, 450), ("crew", 5, 0, 900), ("crew", 3, 1, 450), ("idle", 1, 0, 225), ("idle", 3, 0, 675),
    ("idle", 3, 1, 0), ("idle", 6, 1, 450), ("crew", 9, 2, 900)])
def test_the_stones_laid_are_the_sections_by_the_part_of_its_days_gone(
        made: Catalogue, by: str, days: int, laid: int, stones: int) -> None:
    assert asked(made, carried(made, by, days, laid)) == stones


def test_nobody_carrying_has_laid_none_and_the_card_says_so(made: Catalogue) -> None:
    assert asked(made, new_save(made, 7, 20 * 3600)) == 0
    line = next(x for each in made.lines.values() for x in each if x.id == "bank_stones_text")
    assert spoken(carried(made, "crew", 0), made, line, Seam()).startswith("None of 900 stones")


def test_742_with_nobody_paid_the_card_still_says_a_whole_section(made: Catalogue) -> None:
    line = next(x for each in made.lines.values() for x in each if x.id == "bank_stones_text")
    assert "of 900 stones" in spoken(carried(made, "idle", 1), made, line, Seam())
