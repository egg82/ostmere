"""The town's picture in the view (SC57 to SC59, SC61): what stands there and who, by the story's clock, and nothing from a scene
nobody has read."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId, StretchId
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.game.api import view
from ashfall_app.game.calendar import next_dawn
from ashfall_app.game.drawn import Light, Picture
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.work import Named
from tests.game.shown.leaks import leaks
from tests.game.shown.test_view_small import begun, book
from tests.town.sheets import person, side, spot, thing, town


def street() -> Catalogue:
    """Ann is at the well by day and in bed by night, and Bob at the gate once the scene's `met` is set. So is the arch."""
    made = book()
    drawn = town(
        people=[("i-1", person("ann", side("well"), side("bed"))[1] | {"name": "a stranger"}), person("bob", side("gate"), side("gate"), when="met")],
        spots=[spot("well", 1, (100, 200)), spot("bed", 1, (300, 50)), spot("gate", 1, (500, 400)), spot("yard", 1, (40, 60))],
        scene=[thing("arch", "gate", when="met"), thing("tent", "yard"), thing("lamp", "well", day=None)], states=["met"])
    screens = tuple(s for s in made.screens if s.kind not in ("pages", "people"))
    return replace(made, screens=(*drawn.screens, *screens), people={PersonId("player"): made.people[PersonId("player")], **drawn.people})


def here(unread: bool = False) -> Save:
    save = begun(street(), unread)
    return replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("i-1")}))


def at_hour(save: Save, after_dawn: int) -> Save:
    return replace(save, economy=replace(save.economy, time=next_dawn(save.calendar) + after_dawn))


def drawn(got: View) -> Picture:
    assert got.picture is not None
    return got.picture


@pytest.mark.parametrize(("after_dawn", "light", "ann", "things"), [
    (NIGHTFALL - 1, Light.DAY, (100, 200), ["tent"]), (NIGHTFALL, Light.NIGHT, (300, 50), ["tent", "lamp"])])
def test_the_town_is_drawn_by_the_storys_clock(after_dawn: int, light: Light, ann: tuple[int, int], things: list[str]):
    made = street()
    got = view(at_hour(here(), after_dawn), made)
    there = drawn(got)
    assert there.light is light
    assert [(f.person, f.x, f.y) for f in there.figures] == [("ann", *ann)]
    assert [p.piece for p in there.pieces] == things
    wire = wire_view(got).picture
    assert wire is not None and (wire.drawing, wire.shows, wire.figures[0].name) == ("town", "Town", "a stranger")


def test_what_an_unread_scene_brings_isnt_in_the_picture_before_it_is_read():
    made = street()
    save = at_hour(here(unread=True), 0)
    got = view(save, made)
    assert [p.piece for p in drawn(got).pieces] == ["tent"]
    assert [f.person for f in drawn(got).figures] == ["ann"]
    assert (Named.PERSON, "bob") not in got.names and leaks(got, save, made) == []
    read = view(replace(save, story=replace(save.story, unshown=())), made)
    assert [p.piece for p in drawn(read).pieces] == ["tent", "arch"]
    assert [f.person for f in drawn(read).figures] == ["ann", "bob"]
