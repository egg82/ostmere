"""What no claim has of the player's day (738), in percent, as the day bar counts it (SC42), and that less the second working's claim
(`r_claim_2`, 30). The first working claims 15 (`r_claim`) once it stands, and 15 more stretched to the post (`r_reach_claim`)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, EffectId, StretchId
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save, view
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.story.state import Since


@pytest.mark.parametrize(("stands", "claim", "first", "both"), [(False, 6, 24, 16), (True, 6, 18, 10), (True, 30, 0, 0)])
def test_738_the_day_left_is_the_whole_less_what_the_bar_shows_claimed(
        made: Catalogue, stands: bool, claim: int, first: int, both: int) -> None:
    ident = EffectId("iii-4/r_claim")
    made = replace(made, effects={**made.effects, ident: replace(made.effects[ident], amount=Fraction(claim))})
    save = new_save(made, 7, 20 * 3600)
    if stands:
        seen = {**save.story.seen, BeatId("working_stands"): Since(0, 0)}
        save = replace(save, story=replace(save.story, seen=seen, opened=save.story.opened | {StretchId("iii-4")}))
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("day_left_first", "day_left")] == [first, both]
    assert max(0, round(24 - sum(c.share_bp for c in view(save, made).day.claims) * 24 / 10_000)) == first


def test_741_the_second_working_comes_off_once_when_the_bar_shows_it(made: Catalogue) -> None:
    card = made.cards[CardId("anchor_2")]
    save = new_save(made, 7, 20 * 3600)
    economy = replace(save.economy, cards={**save.economy.cards, card.id: CardState(stage=card.stages or 1)})
    save = replace(save, economy=economy, story=replace(save.story, opened=save.story.opened | {StretchId("iii-8")}))
    shown = round(24 - sum(c.share_bp for c in view(save, made).day.claims) * 24 / 10_000)
    assert shown <= 16
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("day_left_first", "day_left")] == [shown, shown]
