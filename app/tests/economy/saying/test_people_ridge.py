"""Who is on the ridge (737): everybody who is in town at that moment, the player among them."""
from dataclasses import replace

from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.design.saying.sums import Answer
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers, spoken
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save

FEW = PLAYER, *(PersonId(who) for who in ("davy", "lettice", "baldwin", "nest"))


def town(made: Catalogue, **states: Value) -> tuple[Save, Catalogue]:
    """Five of the roster, so that they can be counted by hand, with every stretch open."""
    few = replace(made, people={who: made.people[who] for who in FEW})
    save = story.with_states(new_save(made, 7, 20 * 3600), **states)
    return replace(save, story=replace(save.story, opened=frozenset(s.id for s in made.stretches))), few


def asked(save: Save, made: Catalogue) -> Answer:
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    return numbers(save, made, Seam())(facts)(Ref("game", ("people_ridge",), "game:people_ridge"))


def out(save: Save, who: str, card: str, ends: int | None) -> Save:
    """On a job: one that takes time has an end, one that is worked by the hour has none."""
    economy = save.economy
    trip = Trip((PersonId(who),), (), economy.time, economy.time, {})
    state = CardState(work=Segment(economy.time, 0, 0), ends=ends, trip=trip)
    return replace(save, economy=replace(economy, cards={**economy.cards, CardId(card): state}))


def test_737_whoever_is_in_town_is_counted_and_nobody_at_the_post_the_watch_or_out(made: Catalogue) -> None:
    all_in = {f"{who}_is": "town" for who in FEW}
    assert asked(*town(made, **all_in)) == 5
    save, few = town(made, **{**all_in, "davy_is": "post", "lettice_is": "watch"})
    assert asked(save, few) == 3
    walking = out(save, "baldwin", "walk_1", save.economy.time + 3600)
    assert asked(walking, few) == 2
    assert asked(out(walking, "nest", "bay", None), few) == 1
    assert asked(*town(made, **{**all_in, "player_is": "road"})) == 4


def test_737_the_line_says_none_of_an_empty_town(made: Catalogue) -> None:
    save, few = town(made, **{f"{who}_is": "road" for who in FEW})
    line = next(x for each in made.lines.values() for x in each if x.id == "ridge_all.8")
    assert "none of us" in spoken(save, few, line, Seam())
