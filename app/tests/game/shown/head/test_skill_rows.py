"""Each skill's row on the town's page (SC3): its level, the bar to the next, what that brings and the cards on screen that raise it."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Card
from ashfall_app.economy.state import CardState, Learned
from ashfall_app.game.api import new_save, view
from ashfall_app.game.screen import SkillView, View
from ashfall_app.game.told import Link, LinkTo
from ashfall_app.story.state import Since
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.engine.core.ids import CardId, SkillId
from tests.game.shown.leaks import leaks
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]

SCAVENGING = SkillId("scavenging")


def rows(made: Catalogue, *seen: str, learned: Learned | None = None) -> dict[str, SkillView]:
    new = new_save(made, 11, 0)
    story = replace(new.story, seen={**new.story.seen, **{BeatId(b): Since(0, 1) for b in seen}})
    skills = {SCAVENGING: learned} if learned else {}
    save = replace(new, story=story, economy=replace(new.economy, skills=skills))
    got = view(save, made)
    assert not leaks(got, save, made)
    return {str(s.skill): s for s in got.skills}


def test_no_row_before_the_opening_shows_it(made: Catalogue) -> None:
    assert rows(made) == {}


@pytest.mark.parametrize("first", range(0, 12, 2))
def test_a_row_names_only_cards_on_screen_that_raise_it(made: Catalogue, first: int) -> None:
    raised = 0
    for seed in range(first, first + 2):
        got = view(random_save(made, seed, False), made)
        for row in got.skills:
            cards: list[Card] = [made.cards[c] for c in row.raised_by]
            assert {c.id for c in cards} <= {c.card for c in got.cards} and not any(c.lesson for c in cards)
            assert all(any(case.value == row.skill for case in c.skill) for c in cards)
            raised += len(cards)
    assert raised > 0


def test_a_level_to_come_says_what_it_brings(made: Catalogue) -> None:
    from ashfall_app.economy.skills.tops import lift_of
    lift = next(e for e in made.effects.values() if lift_of(e) == SCAVENGING and str(e.id).startswith("i-0/") and e.sized_hh and not e.same_pace)
    row = rows(made, "t_nail", learned=Learned(lifts=(lift.id,)))["scavenging"]
    assert row.level_to is not None and row.level_from == 0 < row.level_to and row.now.start_value == 0
    assert row.brings == made_word(made, "state:skill_faster").replace("{n}", "2").replace("{p}", "10")


def made_word(made: Catalogue, key: str) -> str:
    return next(str(s.fields["text"]) for s in made.screens if s.id == key)


def stool(made: Catalogue, catalogue: Catalogue, *later: str) -> View:
    """The first night's flint work is done, so the stool and the fireback are on screen, each asking a level."""
    new = new_save(made, 11, 0)
    story = replace(new.story, opened=new.story.opened | {StretchId(s) for s in later})
    save = replace(new, story=story, economy=replace(new.economy, cards={CardId("knap_edge"): CardState(2)}))
    got = view(save, catalogue)
    assert not leaks(got, save, catalogue)
    return got


def test_a_level_a_card_asks_for_is_a_link_to_the_skill(made: Catalogue) -> None:
    card = next(c for c in stool(made, made).cards if c.card == "make_stool")
    assert card.unmet_need and card.unmet_link == Link(LinkTo.SKILL, "woodcutting", card.unmet_need)


def test_after_the_opening_a_card_that_asks_for_a_level_shows_the_row(made: Catalogue) -> None:
    assert not any(s.id == "skill_woodcutting" for s in made.screens if s.kind == "screen")
    untrained = replace(made, cards={k: replace(c, skill=()) for k, c in made.cards.items()})
    later = str(made.stretches[1].id)
    assert "make_stool" in {c.card for c in stool(made, untrained, later).cards}
    assert "woodcutting" in {s.skill for s in stool(made, untrained, later).skills}
    silent = replace(untrained, cards={k: replace(c, needs={}) for k, c in untrained.cards.items()})
    assert "woodcutting" not in {s.skill for s in stool(made, silent, later).skills}


@pytest.mark.parametrize(("stage", "stands"), [(1, True), (0, False)])
def test_a_skill_keeps_its_row_when_the_card_that_brought_it_is_done(made: Catalogue, stage: int, stands: bool) -> None:
    combat, new = SkillId("combat"), new_save(made, 11, 0)
    assert not any(s.id == "skill_combat" for s in made.screens if s.kind == "screen")
    story = replace(new.story, opened=new.story.opened | {StretchId(str(made.stretches[1].id))})
    save = replace(new, story=story, economy=replace(new.economy, cards={CardId("stand_wolves"): CardState(stage)}))
    got = view(save, made)
    assert not leaks(got, save, made)
    assert not any(case.value == combat for c in got.cards for case in made.cards[c.card].skill)
    assert (combat in {s.skill for s in got.skills}) is stands
