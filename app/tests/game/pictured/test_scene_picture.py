"""A scene is told over its own picture (SC12): its backdrop, in its light, with its people, at the moment it tells of."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Not
from ashfall_app.design.ids import PLAYER, BeatId, PersonId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.game.api import advance, view, visit
from ashfall_app.game.calendar import Kept
from ashfall_app.game.drawn import Light, Picture
from ashfall_app.game.save import Save
from ashfall_app.game.work import Named
from tests.game.opening.ends.test_evening_told import THINGS, settled
from tests.game.opening.test_handover import made
from tests.game.shown.leaks import leaks
from tests.story import small
from tests.town.sheets import STRETCHES, one, person, side, spot, thing, town

ANN, BOB = PersonId("ann"), PersonId("bob")


def book(*beats: str, light: str = "day", backdrop: str = "town", lit: str | None = None) -> Catalogue:
    """Each of `beats` sets the state of its own name, which puts a thing of that name in the town. `lit` is how the stretch lights
    the town until the flag `fire`."""
    states = [f"set_{b}" for b in beats]
    sheets = town(
        people=[person("player", side("by_fire"), side("by_fire")), person("ann", side("seat"), side("seat")),
                person("bob", side("seat"), side("seat"))],
        spots=[spot("by_fire", 1, (10, 20)), spot("seat", 2, (300, 40)), spot("patch", 4, (100, 90))],
        scene=[thing(f"thing_{b}", "patch", when=f"set_{b}") for b in beats], states=states,
        pages=[{"place": "town", "name": [{"when": f"set_{beats[0]}", "name": "New"}, {"when": "always", "name": "Old"}],
                "opens": "always", "picture": "town"}],
        pictures=[one("town"), one("map", "as the Map tab")])
    made_beats = tuple(replace(small.beat(b), light=light, backdrop=backdrop, who=(PersonId(PLAYER), ANN), sets=small.sets(**{f"set_{b}": True}))
                       for b in beats)
    got = small.catalogue(beats=made_beats, states=(*(small.state(s) for s in states), small.state("fire")))
    stretches = got.stretches
    if lit:
        cases = (Case(Not(Atom(Fact.STATE, "fire")), lit), Case(ALWAYS, "day"))
        stretches = tuple(replace(s, light=cases) if s.id == small.ONE_ID else s for s in stretches)
    you = Screen("ui-words", "person:player", ALWAYS, {"kind": "person", "text": "You"})
    return replace(got, screens=(*got.screens, *sheets.screens, you), people=sheets.people, stretches=stretches)


def unread(made_: Catalogue) -> Save:
    """A visit that read nothing, with the made-up town's own stretches open too: its records wait on them."""
    save = small.look(small.new(made_), made_, read=False).save
    return replace(save, story=replace(save.story, opened=save.story.opened | {StretchId(s) for s in STRETCHES}))


def told(made_: Catalogue, save: Save) -> Picture:
    got = view(save, made_)
    assert got.scene is not None and got.scene.picture is not None
    wire_view(got)
    return got.scene.picture


def things(picture: Picture) -> list[str]:
    return sorted(p.piece for p in picture.pieces)


def test_each_of_several_unread_scenes_shows_its_own_moment() -> None:
    made_ = book("B1", "B2")
    save = unread(made_)
    assert [s.beat for s in save.story.unshown] == ["B1", "B2"]
    assert things(told(made_, save)) == ["thing_B1"]
    town_now = view(save, made_).picture
    assert town_now is not None and things(town_now) == []
    read = replace(save, story=replace(save.story, unshown=save.story.unshown[1:]))
    assert things(told(made_, read)) == ["thing_B1", "thing_B2"]


def test_everybody_of_the_scene_stands_in_it_and_the_picture_looks_at_them() -> None:
    made_ = book("B1")
    picture = told(made_, unread(made_))
    at = {f.person: (f.x, f.y) for f in picture.figures}
    assert at == {PLAYER: (10, 20), ANN: (300, 40), BOB: (330, 40)}
    assert picture.focus is not None and (picture.focus.x, picture.focus.y) == at[ANN]


def test_somebody_of_the_scene_with_no_spot_is_in_its_picture_and_not_in_the_places_own() -> None:
    made_ = book("B1")
    cat = town(people=[person("cat", side("yard"), side("yard"))], spots=[spot("yard", 2, (500, 50), where="post")])
    beats = {i: replace(b, who=(*b.who, PersonId("cat"))) for i, b in made_.beats.items()}
    made_ = replace(made_, beats=beats, screens=(*made_.screens, *cat.screens), people={**made_.people, **cat.people})
    save = unread(made_)
    assert {f.person: (f.x, f.y) for f in told(made_, save).figures}[PersonId("cat")] == (24, 20)
    own = view(save, made_).picture
    assert own is not None and "cat" not in {f.person for f in own.figures}


def test_the_words_of_the_picture_are_those_from_before_the_scene() -> None:
    made_ = book("B1")
    assert told(made_, unread(made_)).shows == "Old"


def test_a_scene_has_its_own_light() -> None:
    made_ = book("B1", light="night")
    assert told(made_, unread(made_)).light is Light.NIGHT


@pytest.mark.parametrize(("lit", "light", "want"), [
    ("cold", "day", Light.COLD), ("dark", "day", Light.DARK), ("dusk", "day", Light.DUSK), ("night", "day", Light.NIGHT),
    ("cold", "night", Light.NIGHT), ("night", "dusk", Light.DUSK),
])
def test_a_day_scene_is_drawn_in_the_towns_light_where_the_story_lights_it(lit: str, light: str, want: Light) -> None:
    made_ = book("B1", light=light, lit=lit)
    assert told(made_, unread(made_)).light is want


def test_the_towns_light_is_the_one_from_before_what_the_scene_itself_sets() -> None:
    made_ = book("B1", lit="cold")
    beats = {i: replace(b, sets=small.sets(set_B1=True, fire=True)) for i, b in made_.beats.items()}
    made_ = replace(made_, beats=beats)
    assert told(made_, unread(made_)).light is Light.COLD


def test_a_day_scene_of_a_stretch_that_lights_nothing_stays_day_whatever_the_town_is() -> None:
    made_ = book("B1")
    save = unread(made_)
    night = replace(save, calendar=replace(save.calendar, kept=Kept(Light.NIGHT, save.economy.time + 1)))
    assert told(made_, night).light is Light.DAY


def test_a_backdrop_with_no_size_has_no_picture() -> None:
    made_ = book("B1", backdrop="map")
    got = view(unread(made_), made_)
    assert got.scene is not None and got.scene.picture is None


def test_the_evening_is_told_over_what_came_up_as_it_landed() -> None:
    save = settled()
    later = advance(save, made(), save.economy.time + 45).save
    at = visit(later, made(), later.economy.time, True).save
    assert at.story.unshown[0].beat == BeatId("t_evening")
    got = view(at, made())
    assert got.scene is not None and got.scene.picture is not None
    assert set(THINGS) <= set(things(got.scene.picture))
    assert got.scene.picture.light is Light.DUSK


def test_whom_the_scene_only_hears_is_not_in_its_picture() -> None:
    made_ = book("a")
    heard = replace(made_, beats={k: replace(v, heard=(ANN,)) for k, v in made_.beats.items()})
    assert [f.person for f in told(heard, unread(heard)).figures] == [PLAYER, BOB]


def test_somebody_nobody_has_met_is_not_in_a_scenes_picture_unless_the_scene_has_them() -> None:
    """SC52: she stands where the scene is told, is no part of it, and the town's picture has never drawn her."""
    made_ = book("B1", backdrop="post")
    cat = town(people=[person("cat", side("yard"), side("yard"))], spots=[spot("yard", 2, (500, 50), where="post")], pictures=[one("post")])
    made_ = replace(made_, screens=(*made_.screens, *cat.screens), people={**made_.people, **cat.people})
    save, her = unread(made_), PersonId("cat")
    got = view(save, made_)
    assert got.scene is not None and got.scene.picture is not None and her not in {f.person for f in got.scene.picture.figures}
    assert (Named.PERSON, "cat") not in got.names and leaks(got, save, made_) == []
    met = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset({her}))))
    now = view(met, made_)
    assert now.scene is not None and now.scene.picture is not None and her in {f.person for f in now.scene.picture.figures}
    assert (Named.PERSON, "cat") in now.names
