"""The road's page: the next raid, what stands there and what each guard costs, on the compiled sheets (SC35)."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId, StretchId
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import advance, new_save, visit
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.screen import RaidView
from ashfall_app.game.show.whole import shown
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
DAY = 24 * HOUR


def raided_town(made: Catalogue, **states: str) -> Save:
    """A Drift with the road to the post open, its second raid told, the bill begun, and food and wood in store."""
    save = visit(past_opening(new_save(made, 7, 20 * HOUR), made), made, 0, True).save
    said = {StateId(k): v for k, v in {"season": "drift", "site": True, **states}.items()}
    story = replace(save.story, states={**save.story.states, **said}, seen={**save.story.seen, BeatId("raid_2"): Since(0, 1), BeatId("clear_turn"): Since(0, 1)},
                    opened=save.story.opened | {StretchId("ii-5")})
    held = {StoreId(s): Segment(0, units(n), 0) for s, n in (("meals", 400), ("charwood", 400))}
    return replace(save, story=story, economy=replace(save.economy, stores={**save.economy.stores, **held}))


def road(save: Save, made: Catalogue) -> RaidView:
    (raid,) = [r for r in shown(save, made, Seam()).raids if r.road == "post" and r.forecast]
    return raid


def test_the_raid_that_comes_is_the_one_on_the_page(made: Catalogue) -> None:
    save = raided_town(made)
    said = road(save, made)
    eve, after, n = _to_the_raid(save, made)
    before = road(eve, made)
    assert (before.place, before.loses[:1]) == (said.place, said.loses[:1])
    (place, store, lost) = after.economy.raids.untold[0]
    assert (place, ((store, lost),)) == (said.place, said.loses[:1])
    assert after.economy.raids.untold == advance(save, made, n * DAY).save.economy.raids.untold, "a day at a time and in one go"


def _to_the_raid(save: Save, made: Catalogue) -> tuple[Save, Save, int]:
    """The save a day before a raid came, the one after, and that day's number."""
    for n in range(1, 9):
        eve, save = save, advance(save, made, n * DAY).save
        if save.economy.raids.untold:
            return eve, save, n
    raise AssertionError("no raid came")


def test_a_guard_that_stands_turns_it_away_and_has_its_cost(made: Catalogue) -> None:
    open_road = road(raided_town(made), made)
    assert open_road.guards == () and not open_road.turned and open_road.guard_rows == () and open_road.loses
    guarded = road(raided_town(made, **{f"guard_{open_road.place}": "escort"}), made)
    assert (guarded.place, guarded.guards, guarded.turned, guarded.loses) == (open_road.place, ("escort",), True, ())
    assert [r.guard for r in guarded.guard_rows] == [f"guard_{open_road.place}"]
    save = raided_town(made, guard_line="escort", season="still")
    (line,) = road(replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iv-4")})), made).guard_rows
    assert line.guard == "guard_line" and (line.cost or line.hours)


def test_a_guard_that_no_bill_has_yet_has_no_cost_to_show(made: Catalogue) -> None:
    save = raided_town(made, guard_food="escort", guard_wood="escort")
    assert len(road(save, made).guard_rows) == 2
    early = replace(save, story=replace(save.story, seen={b: at for b, at in save.story.seen.items() if b != "clear_turn"}))
    assert road(early, made).guard_rows == () and road(early, made).guards == ("escort",)


def test_a_word_that_the_sheets_lack_goes_by_its_id_and_fills_when_it_comes(made: Catalogue) -> None:
    save = raided_town(made, guard_wood="escort")
    (sent,) = [r for r in wire_view(shown(save, made, Seam())).roads if r.road == "post"]
    assert sent.raids is not None and sent.turned is not None and [g.id for g in sent.standing] == ["escort"]
    assert sent.raids.name and sent.standing[0].name and sent.turned.name
    had = next(s for s in made.screens if s.kind == "ui-words")
    ids = ("value:raid_where=wood", "value:raid_guard=escort", "state:raid_turned")
    bare = replace(made, screens=tuple(s for s in made.screens if s.id not in ids))
    (sent,) = [r for r in wire_view(shown(save, bare, Seam())).roads if r.road == "post"]
    assert sent.raids is not None and (sent.raids.id, sent.raids.name, sent.standing[0].id, sent.standing[0].name) == ("wood", None, "escort", None)
    rows = tuple(replace(had, id=i, fields={"text": f"word {n}"}) for n, i in enumerate(ids))
    worded = replace(made, screens=(*(s for s in made.screens if s.id not in ids), *rows))
    (sent,) = [r for r in wire_view(shown(save, worded, Seam())).roads if r.road == "post"]
    assert sent.raids is not None and sent.turned is not None
    assert (sent.raids.id, sent.raids.name, sent.standing[0].name, sent.turned.name) == ("wood", "word 0", "word 1", "word 2")


def test_after_the_ending_the_cost_is_left_out(made: Catalogue) -> None:
    save = raided_town(made, guard_food="escort", o_go_on="stay")
    assert [r.cost for r in road(save, made).guard_rows] == [None]
