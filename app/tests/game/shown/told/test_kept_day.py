"""A line of "What happened" is of the day the journal has it on (rulings 449 and 420): in the opening the night's end makes Day 2,
whatever the dawns. A scene read later is still of the day it was told."""
from dataclasses import replace

from ashfall_app.design.ids import BeatId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.actions import SceneShown
from ashfall_app.game.api import Done, act, look, new_save, recorded, view, visit
from ashfall_app.game.page import LastVisit, Look, told
from ashfall_app.game.save import Save
from ashfall_app.game.views.book import BookPart
from ashfall_app.story.state import Said
from tests.design.design_sheets import compiled

MORNING = BeatId("t_h1")
"""The scene that ends the first day."""


def after_the_night() -> Save:
    save = new_save(compiled(), 1, 40_000)
    cards = {CardId(c): CardState(stage=1) for c in ("strike_fire", "night")}
    save = replace(save, economy=replace(save.economy, cards=cards), calendar=replace(save.calendar, days=1))
    return visit(save, compiled(), 60, True).save


def titles(save: Save) -> list[str]:
    [part] = [p for p in view(save, compiled()).book if p.part is BookPart.HAPPENED]
    return [page.title for page in part.pages]


def test_the_first_day_is_day_1_and_what_follows_the_night_is_day_2() -> None:
    made = compiled()
    now, days = after_the_night(), dict[str, set[int]]()
    while now.story.unshown:
        beat = now.story.unshown[0].beat
        scene = {str(s.line) for s in now.story.unshown[0].lines}
        done = act(now, made, now.economy.time, SceneShown(beat), now.actions)
        assert isinstance(done, Done)
        for kept in done.said:
            days.setdefault("scene" if beat == MORNING and str(kept.line.line) in scene else "after", set()).add(kept.day)
        now = done.save
    assert days["scene"] == {-1}
    assert titles(now)[0] == "Day 1"
    talk = LastVisit(talk=(Said(LineKey("chatter.13"), "Hm.", 0),))
    spoke = visit(replace(now, page=told(now.page, False, talk)), made, now.economy.time, False)
    assert spoke.said == () and titles(spoke.save) == ["Day 1"]
    after, kept = recorded(look(spoke.save, made, spoke.save.economy.time, Look(), frozenset(), frozenset({LineKey("chatter.13")})), made)
    assert [(str(x.line.line), x.day) for x in kept] == [("chatter.13", 0)]
    assert titles(after) == ["Day 1", "Day 2"]


def test_a_scene_read_days_later_goes_on_the_page_of_the_day_it_was_told() -> None:
    made = compiled()
    save = after_the_night()
    first = save.story.unshown[0]
    late = replace(save, calendar=replace(save.calendar, days=save.calendar.days + 3))
    done = act(late, made, late.economy.time, SceneShown(first.beat), late.actions)
    assert isinstance(done, Done)
    of = {x.day for x in done.said if x.line.line in {s.line for s in first.lines}}
    assert of == {first.lines[0].dawn} == {-1}
