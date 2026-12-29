"""A line of "What happened" is of the day the journal has it on (rulings 449 and 420): in the opening the night's end makes Day 2,
whatever the dawns. A scene read later is still of the day it was told."""
from dataclasses import replace

from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import SceneShown
from ashfall_app.game.api import Done, act, new_save, visit
from ashfall_app.game.save import Save
from tests.design.design_sheets import compiled

def after_the_night() -> Save:
    save = new_save(compiled(), 1, 40_000)
    cards = {CardId(c): CardState(stage=1) for c in ("strike_fire", "night")}
    save = replace(save, economy=replace(save.economy, cards=cards), calendar=replace(save.calendar, days=1))
    return visit(save, compiled(), 60, True).save


def test_a_scene_read_days_later_goes_on_the_page_of_the_day_it_was_told() -> None:
    made = compiled()
    save = after_the_night()
    first = save.story.unshown[0]
    late = replace(save, calendar=replace(save.calendar, days=save.calendar.days + 3))
    done = act(late, made, late.economy.time, SceneShown(first.beat), late.actions)
    assert isinstance(done, Done)
    of = {x.day for x in done.said if x.line.line in {s.line for s in first.lines}}
    assert of == {first.lines[0].dawn} == {-1}
