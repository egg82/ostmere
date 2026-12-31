"""The town's picture in the view (SC57 to SC59, SC61): what stands there and who, by the story's clock, and nothing from a scene
nobody has read."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.asked import seen
from ashfall_app.api.game.requests import LookRequest
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.ids import PersonId, StateId, StretchId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.game.api import look, view
from ashfall_app.game.calendar import next_dawn
from ashfall_app.game.drawn import Picture
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.sharing import Seam
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.seen import people_drawn
from ashfall_app.game.work import Named
from tests.game.shown.acquainted import knows
from tests.game.shown.leaks import leaks, may
from tests.game.shown.test_view_small import begun, book
from tests.town.sheets import Json, person, side, spot, thing, town


def street(*more: tuple[str, Json]) -> Catalogue:
    """Ann is at the well by day and in bed by night, and Bob at the gate once the scene's `met` is set. So is the arch."""
    made = book()
    drawn = town(
        people=[("i-1", person("ann", side("well"), side("bed"))[1] | {"name": "a stranger"}), person("bob", side("gate"), side("gate"), when="met"), *more],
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


def sleeper() -> Catalogue:
    """Eve works elsewhere by day and sleeps in town, and the roster doesn't count her in town."""
    made = street(person("eve", None, side("yard")))
    return replace(made, people={**made.people, PersonId("eve"): (Case(ALWAYS, False),)})


@pytest.mark.parametrize("known", [False, True])
def test_whoever_waits_at_the_edge_is_drawn_once_met_and_nobody_is_met_by_it(known: bool):
    made = street(person("eve", side("yard"), side("yard"), when="eve_is=edge"))
    of = StateId("eve_is")
    made = replace(made, states={**made.states, of: StateDef(of, StateKind.CHOICE, ("unmet", "edge", "town"), "unmet", None)},
                   people={**made.people, PersonId("eve"): (Case(Atom(Fact.STATE, of, Op.IS, "town"), True),)})
    save = at_hour(here(), 0)
    save = replace(save, story=replace(save.story, states={**save.story.states, of: "edge"}))
    save = knows(save, ("eve",)) if known else save
    now = desk(save, made, Seam())
    assert ("eve" in {f.person for f in drawn(view(save, made)).figures}) is known
    assert ("eve" in now.met) is known


def told(save: Save, made: Catalogue, *people: str) -> Save:
    """The page says these are drawn in the town's picture that it has on screen."""
    sent = seen(LookRequest(card_ids=[], question_ids=[], page_ids=[], note_ids=[], other_ids=[], people_ids=[*people]), made)
    return look(save, made, save.economy.time, replace(sent.look, people=people_drawn(save, made, sent.people)), frozenset())


def test_a_newcomer_of_the_night_is_a_leak_by_day_until_they_were_drawn():
    before, made = street(), sleeper()
    night = told(at_hour(here(), NIGHTFALL), before, *(f.person for f in drawn(view(at_hour(here(), NIGHTFALL), before)).figures))
    assert night.page.looked.people == {"ann"}, "a night was shown before eve came"
    for save, met in ((night, False), (told(night, made, "ann", "eve"), True)):
        day = at_hour(save, 0)
        got = view(day, made)
        named = replace(got, names={**got.names, (Named.PERSON, "eve"): "Eve"})
        assert ("eve" in may(day, made).people) is met
        assert ("name person eve" in leaks(named, day, made)) is not met


@pytest.mark.parametrize("unread", [False, True])
def test_only_whom_the_picture_draws_now_is_kept_of_what_the_page_tells(unread: bool):
    made = sleeper()
    save = at_hour(here(unread=True), 0)
    save = save if unread else replace(save, story=replace(save.story, unshown=()))
    save = told(save, made, "ann", "bob", "eve", "nobody")
    assert save.page.looked.people == ({"ann"} if unread else {"ann", "bob"})
