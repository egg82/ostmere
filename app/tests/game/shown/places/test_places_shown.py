"""A place's page in the view (SC32): who is there, its picture and what happened there."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId, PlaceId, StretchId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.economy import small
from tests.story import small as told
from tests.game.shown.leaks import leaks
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


def test_a_place_that_hasnt_opened_has_nobody():
    made = outpost(opens="met")
    assert at(here(made), made) == {ANN: TOWN}


def test_whoever_hasnt_been_met_isnt_drawn_at_a_place():
    made = outpost()
    save = here(made)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset((ANN,)))))
    got = view(save, made)
    assert [p.picture.figures for p in got.places if p.place == POST and p.picture] == [()] and leaks(got, save, made) == []
