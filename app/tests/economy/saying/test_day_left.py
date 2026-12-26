"""What the two workings leave of the player's day (EN73), in percent: the first claims 15, or 30 once it is stretched to the post
(`r_claim`, `r_reach_claim`), and the second 30 (`r_claim_2`). A price is read before it is paid, so nothing held reads alike."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import StretchId
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam


@pytest.mark.parametrize(("joined", "first", "both"), [(False, 85, 55), (True, 70, 40)])
def test_the_day_left_is_the_whole_less_what_the_workings_claim(made: Catalogue, joined: bool, first: int, both: int) -> None:
    save = new_save(made, 7, 20 * 3600)
    if joined:
        save = story.with_states(save, anchor_at="forge")
        cards = {**save.economy.cards, CardId("far_anchor"): CardState(stage=1)}
        opened = save.story.opened | {StretchId("iii-5")}
        save = replace(save, story=replace(save.story, opened=opened), economy=replace(save.economy, cards=cards))
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("day_left_first_pct", "day_left_pct")] == [first, both]
