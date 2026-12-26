"""A sound placed on a line (SC62) is in the view only with that line: nothing of it goes out before."""
from collections.abc import Mapping
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.game.drawn import PlacedOn, Plays, SoundView
from ashfall_app.game.show.sound.sounds import sounds
from ashfall_app.game.show.desk import desk
from ashfall_app.game.known import Seam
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
