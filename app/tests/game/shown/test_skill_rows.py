"""Each skill's row on the town's page (SC3): its level, the bar to the next, what that brings and the cards on screen that raise it."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Card
from ashfall_app.economy.state import Learned
from ashfall_app.game.api import new_save, view
from ashfall_app.game.screen import SkillView
from ashfall_app.story.state import Since
from ashfall_app.design.ids import BeatId
from ashfall_app.engine.core.ids import SkillId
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


def test_a_row_names_only_cards_on_screen_that_raise_it(made: Catalogue) -> None:
    raised = 0
    for seed in range(12):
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
    assert row.brings == made_word(made, "state:skill_faster").replace("{n}", "2")


def made_word(made: Catalogue, key: str) -> str:
    return next(str(s.fields["text"]) for s in made.screens if s.id == key)
