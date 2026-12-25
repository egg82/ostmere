"""A place's page in the view (SC32): who is there, its picture and what happened there."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.ids import BeatId, PersonId, PlaceId, StateId, StretchId
from ashfall_app.design.sides import words
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.drawn import PlaceView
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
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


def shown_with(made: Catalogue, states: dict[str, str | bool] | None = None, cards: dict[str, CardState] | None = None, seen: tuple[str, ...] = ()):
    """The view at the post, with what is given set over it."""
    save = at_the_post(made)
    story = replace(save.story, states={**save.story.states, **{StateId(k): v for k, v in (states or {}).items()}},
                    seen={**save.story.seen, **{BeatId(b): Since(1, 1) for b in seen}})
    economy = replace(save.economy, cards={**save.economy.cards, **{CardId(k): v for k, v in (cards or {}).items()}})
    save = replace(save, story=story, economy=economy)
    got = view(save, made)
    assert leaks(got, save, made) == []
    return got


def page_of(got: View, place: str) -> PlaceView:
    return next(p for p in got.places if p.place == PlaceId(place))


def said(made: Catalogue, place: str, key: str) -> list[str]:
    [record] = [s for s in made.screens if s.kind == "pages" and s.id == place]
    return [c.value for c in words(record.fields[key])]


def test_a_shut_place_folds_to_what_it_became_and_unfolds_when_it_is_opened_again(made: Catalogue):
    shut = shown_with(made, {"post_way": "home", "post_relit": False, "o_go_on": False})
    assert [page_of(shut, "post").became] == said(made, "post", "became")
    assert page_of(shown_with(made, {"post_way": "stay", "post_cold": False, "o_go_on": False}), "post").became is None


def test_a_place_is_reached_by_the_first_line_that_holds(made: Catalogue):
    city, flats = said(made, "watch", "reached")
    open_watch = ("near_bank",)
    assert page_of(shown_with(made, {"city_open": True}, seen=open_watch), "watch").reached == city
    assert page_of(shown_with(made, {"city_open": False}, seen=open_watch), "watch").reached == flats


def test_a_count_stands_on_its_places_page_with_its_number(made: Catalogue):
    row = next(s for s in made.screens if s.kind == "ui-words" and s.id == "screen:map_stair")
    got = shown_with(made, cards={"lampway": CardState(stage=3)}, seen=("Y10",))
    assert page_of(got, "lift").counts == (str(row.fields["text"]).replace("{n}", "3"),)
    assert page_of(got, "post").counts == ()


def test_words_for_a_road_stand_on_the_roads_page(made: Catalogue):
    row = next(s for s in made.screens if s.kind == "ui-words" and s.id == "screen:line_blind")
    trip = Trip((next(iter(made.people)),), (), 0, 90, {})
    got = shown_with(made, cards={"meet_walk": CardState(trip=trip, ends=90)})
    [road] = [r for r in got.raids if r.road == POST]
    assert road.words == (row.fields["text"],) and not road.forecast
    assert [r.posted for r in wire_view(got).roads] == [[row.fields["text"]]]


def test_a_place_says_each_jobs_name_once():
    made = outpost()
    jobs = {CardId(n): replace(small.card(n), place=POST) for n in ("dug", "roofed", "dug_again")}
    lines = {f"card:{n}": (replace(told.line(f"name_{n}", f"card:{n}"), text="Dig" if n != "roofed" else "Roof"),) for n in jobs}
    made = replace(made, cards={**made.cards, **jobs}, lines={**made.lines, **lines})
    save = here(made)
    finished = {**save.economy.cards, **{n: CardState(stage=1) for n in jobs}}
    since = {**save.story.since, "dug": Since(1, 1), "roofed": Since(2, 1), "dug_again": Since(3, 1)}
    save = replace(save, economy=replace(save.economy, cards=finished), story=replace(save.story, since=since))
    assert page_of(view(save, made), "post").past == ("Dig", "Roof")
