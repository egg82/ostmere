"""A place's page in the view (SC32): who is there, its picture and what happened there."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.ids import PersonId, PlaceId, StateId, StretchId
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy import small
from tests.story import small as told
from tests.game.shown.leaks import leaks
from tests.game.shown.random_saves import random_save
from tests.game.shown.test_view_small import begun, book
from tests.story.conftest import made
from tests.town.sheets import person, side, spot, town

__all__ = ["made"]

ANN, BOB = PersonId("ann"), PersonId("bob")
TOWN, POST = PlaceId("town"), PlaceId("post")
BUILD = CardId("build")


def outpost(opens: str = "always") -> Catalogue:
    """Ann's record puts her at the well, in town, and Bob's in the hut at the post."""
    made = book()
    drawn = town(people=[person("ann", side("well"), side("well")), person("bob", side("hut"), side("hut"))],
                 spots=[spot("well", 1, (100, 200)), spot("hut", 1, (60, 90), where="post")],
                 pages=[{"place": "town", "name": "Town", "opens": "always", "picture": "town"},
                        {"place": "post", "name": "The post", "opens": opens, "picture": "post"}], states=["met"])
    build = replace(small.card("build"), place=POST, stages=2)
    screens = tuple(s for s in made.screens if s.kind not in ("pages", "people"))
    return replace(made, screens=(*drawn.screens, *screens), cards={**made.cards, BUILD: build},
                   lines={**made.lines, "card:build": (told.line("name_build", "card:build"),)},
                   people={PersonId("player"): made.people[PersonId("player")], **drawn.people})


def here(made: Catalogue) -> Save:
    save = begun(made)
    looked = replace(save.page.looked, people=frozenset((ANN, BOB)))
    return replace(save, page=replace(save.page, looked=looked), story=replace(save.story, opened=save.story.opened | {StretchId("i-1")}))


def at(save: Save, made: Catalogue) -> dict[PersonId, PlaceId | None]:
    got = view(save, made)
    assert leaks(got, save, made) == []
    return {p.person: p.place for p in got.people}


def on(save: Save, who: PersonId, ends: int | None) -> Save:
    state = CardState(trip=Trip((who,), (), 0, ends or 0, {}), ends=ends, work=None if ends else Segment(0, 0, 0))
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, BUILD: state}))


def test_somebody_is_listed_at_the_place_whose_picture_draws_them():
    made = outpost()
    assert at(here(made), made) == {ANN: TOWN, BOB: POST}


def test_a_place_that_hasnt_opened_has_nobody():
    made = outpost(opens="met")
    assert at(here(made), made) == {ANN: TOWN}


def test_a_party_at_work_is_at_the_cards_place_and_one_on_the_way_at_neither_end():
    made = outpost()
    assert at(on(here(made), ANN, None), made) == {ANN: POST, BOB: POST}
    assert at(on(here(made), ANN, 900), made) == {BOB: POST}


def at_the_post(made: Catalogue) -> Save:
    """The post's page open, and everybody who can be sent there sent."""
    page = next(s for s in made.screens if s.kind == "pages" and s.id == "post")
    assert isinstance(page.when, Atom) and page.when.fact is Fact.STATE
    save = random_save(made, 4, unread=False)
    sent = {StateId(f"{p}_is"): "post" for p in made.people if "post" in getattr(made.states.get(StateId(f"{p}_is")), "values", ())}
    story = replace(save.story, states={**save.story.states, **sent, page.when.name: True}, opened=frozenset(s.id for s in made.stretches))
    return replace(save, story=story, page=replace(save.page, looked=replace(save.page.looked, people=frozenset(made.people))))


def test_in_the_real_catalogue_somebody_is_at_the_post(made: Catalogue):
    assert [p for p in view(at_the_post(made), made).people if p.place == POST]


def test_each_places_page_has_its_picture_and_who_is_drawn_in_it_is_named():
    made = outpost()
    got = view(here(made), made)
    pictures = {p.place: p.picture for p in got.places}
    there = pictures[POST]
    assert there is not None and there.picture == "post" and [f.person for f in there.figures] == ["bob"]
    assert pictures[TOWN] == got.picture and leaks(got, here(made), made) == []
    [wired] = [p for p in wire_view(got).places if p.place == POST]
    assert wired.picture is not None and wired.picture.figures[0].name


def test_whoever_hasnt_been_met_isnt_drawn_at_a_place():
    made = outpost()
    save = here(made)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset((ANN,)))))
    got = view(save, made)
    assert [p.picture.figures for p in got.places if p.place == POST and p.picture] == [()] and leaks(got, save, made) == []


def test_in_the_real_catalogue_the_post_has_a_picture(made: Catalogue):
    pictures = {p.place: p.picture for p in view(at_the_post(made), made).places}
    there = pictures[POST]
    assert there is not None and there.figures


def test_a_places_past_is_the_jobs_finished_there_oldest_first():
    made = outpost()
    jobs = {CardId(n): replace(small.card(n), place=place) for n, place in (("dug", POST), ("roofed", POST), ("swept", TOWN), ("unbuilt", POST))}
    lines = {f"card:{n}": (told.line(f"name_{n}", f"card:{n}"),) for n in jobs}
    made = replace(made, cards={**made.cards, **jobs}, lines={**made.lines, **lines})
    save = here(made)
    finished = {**save.economy.cards, **{CardId(n): CardState(stage=1) for n in ("dug", "roofed", "swept")}}
    since = {**save.story.since, "dug": Since(5, 1), "roofed": Since(2, 1), "swept": Since(1, 1)}
    save = replace(save, economy=replace(save.economy, cards=finished), story=replace(save.story, since=since))
    got = view(save, made)
    assert {p.place: p.past for p in got.places} == {TOWN: (), POST: ("name_roofed", "name_dug")}
    assert leaks(got, save, made) == []


def test_in_the_real_catalogue_a_job_finished_at_the_post_is_in_its_past(made: Catalogue):
    card = next(c for c in made.cards.values() if c.place == POST and c.stages is not None and not c.passes and f"card:{c.id}" in made.lines)
    save = at_the_post(made)
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, card.id: CardState(stage=card.stages or 0)}))
    assert [p.past for p in view(save, made).places if p.place == POST and p.past]
