"""A scene is told over its own picture (SC12): its backdrop, in its light, with its people, at the moment it tells of."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Not
from ashfall_app.design.ids import PLAYER, BeatId, PersonId, StretchId
from ashfall_app.design.records import Line, OnStage, Screen
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance, view, visit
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
    made_beats = tuple(replace(small.beat(b), light=light, backdrop=(Case(ALWAYS, backdrop),), who=(PersonId(PLAYER), ANN), sets=small.sets(**{f"set_{b}": True}))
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


def test_the_words_of_the_picture_are_those_from_before_the_scene() -> None:
    made_ = book("B1")
    assert told(made_, unread(made_)).shows == "Old"
    cases = (Case(Atom(Fact.STATE, "set_B1"), "map"), Case(ALWAYS, "town"))
    made_ = replace(made_, beats={i: replace(b, backdrop=cases) for i, b in made_.beats.items()})
    assert told(made_, unread(made_)).shows == "Old"


def test_the_towns_light_is_the_one_from_before_what_the_scene_itself_sets() -> None:
    made_ = book("B1", lit="cold")
    beats = {i: replace(b, sets=small.sets(set_B1=True, fire=True)) for i, b in made_.beats.items()}
    made_ = replace(made_, beats=beats)
    assert told(made_, unread(made_)).light is Light.COLD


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


@pytest.mark.parametrize(("lands", "says", "crosses", "left", "there"), [
    ("visit", "telling", True, -9, False), ("visit", "ann", True, -9, True), ("walk", "telling", True, -9, True),
    ("home", "telling", True, -9, True), ("visit", "telling", False, -9, True), ("visit", "telling", True, 0, True)])
def test_1305_whoever_is_out_on_a_job_and_says_nothing_is_not_in_a_scenes_picture(lands: str, says: str, crosses: bool, left: int, there: bool) -> None:
    """Unless the scene is that job's, or tells their coming home from the one before it. A job in the town takes nobody away, and nor does
    one that they leave on once the scene has happened."""
    made_ = book("a")
    save, a = unread(made_), BeatId("a")
    lines: dict[object, tuple[Line, ...]] = {**made_.lines, "a": tuple(replace(x, who=says) for x in made_.lines["a"])}
    beat = made_.beats[a] if lands == "visit" else replace(made_.beats[a], lands=OnStage(CardId(lands), 1))
    made_ = replace(made_, beats={a: beat}, lines=lines, cards={CardId(c): replace(small.card(c), crosses=crosses) for c in ("walk", "home")})
    at = save.economy.time
    cards = {CardId("walk"): CardState(trip=Trip((ANN,), (), at + left, at + 99, {})), CardId("home"): CardState(stage=1, last_trip=Trip((ANN,), (), 0, 1, {}))}
    save = replace(save, page=replace(save.page, happened={a: at}), economy=replace(save.economy, cards={**save.economy.cards, **cards}))
    got = view(save, made_).scene
    assert got is not None and got.picture is not None
    assert (ANN in {f.person for f in got.picture.figures}) is there
