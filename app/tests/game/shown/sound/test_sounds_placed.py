"""A sound placed on a line (SC62) is in the view only with that line: nothing of it goes out before."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.design.ids import BeatId
from ashfall_app.game.drawn import PlacedOn, Plays, SoundView
from ashfall_app.game.show.sound.sounds import sounds
from ashfall_app.game.show.desk import desk
from ashfall_app.game.known import Seam
from ashfall_app.story.state import Scene, Said, Since
from tests.game.shown.sound.test_sounds_shown import sound
from tests.game.shown.test_view_small import begun
from tests.story import small


def heard(*lines: str, fields: Mapping[str, object] = {}) -> tuple[SoundView, ...]:
    made = small.catalogue()
    made = replace(made, screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),
                            sound("song", str(made.stretches[0].id), "music", ALWAYS, **{"on_line": ("l2", "l3"), **fields})))
    return sounds(desk(begun(made), made, Seam()), lines)


def test_nothing_of_it_is_sent_before_a_line_of_its_scene_is() -> None:
    assert heard() == ()
    assert heard("l1", "l9") == ()


def test_with_its_line_it_comes_with_the_names_that_are_there() -> None:
    (got,) = heard("l1", "l2", "l4", fields={"far_line": "l1", "off_line": {"line": "l4", "how": "cut"}})
    assert (got.sound, got.plays, got.pieces) == ("song", Plays.MUSIC, ("r_song",))
    assert got.placed == PlacedOn(("l2",), ("l1",), "l4", True)
    (bare,) = heard("l3")
    assert bare.placed == PlacedOn(("l3",), (), None, False)


def after(*, read: bool, unread: bool = False, plays: str = "bed", **fields: object) -> tuple[SoundView, ...]:
    """What is listed once none of the sound's lines is in the view."""
    made = small.catalogue(lines=(small.line("l2", "B1"),))
    made = replace(made, screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),
                                  sound("hum", str(made.stretches[0].id), plays, ALWAYS, on_line="l2", **fields)))
    save = begun(made)
    scene = Scene(BeatId("B1"), (Said(LineKey("l2"), "l2", 0),))
    save = replace(save, story=replace(save.story, seen={BeatId("B1"): Since(0, 1)} if read else {}, unshown=(scene,) if unread else ()))
    return sounds(desk(save, made, Seam()), ())


def test_a_bed_with_no_off_line_is_listed_past_its_scene_while_it_holds() -> None:
    (got,) = after(read=True)
    assert got.placed == PlacedOn((), (), None, False)


@pytest.mark.parametrize(("read", "unread", "plays"), [(False, False, "bed"), (True, True, "bed"), (True, False, "music")])
def test_no_other_placed_sound_is_listed_without_its_line(read: bool, unread: bool, plays: str) -> None:
    assert after(read=read, unread=unread, plays=plays) == ()


def test_a_bed_with_an_off_line_is_not_listed_without_its_lines() -> None:
    assert after(read=True, off_line={"line": "l2", "how": "cut"}) == ()
