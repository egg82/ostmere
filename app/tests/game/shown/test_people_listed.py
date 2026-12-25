"""The town's list of people (ruling 522): whoever is met and in town now, the player left out. `doing` is the whole sentence, and names a card
only where that card is on screen."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import Crew, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import CrewId, EffectId, PersonId, PlaceId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardShare, CardState, Day, Hurt, Mix, Trip
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.api import view
from ashfall_app.game.drawn import PersonView
from ashfall_app.game.page import CardLook
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.work import Named
from tests.economy.small import line
from tests.game.shown.leaks import leaks
from tests.game.shown.random_saves import random_save
from tests.game.shown.test_view_small import begun, book
from tests.story.conftest import made

__all__ = ["made"]

ANN, BOB, PLAYER = PersonId("ann"), PersonId("bob"), PersonId("player")
DIG, SAW, WALK = CardId("dig"), CardId("saw"), CardId("walk")
HEARTH = CrewId("hearth")


def game(*standing: CardId) -> Catalogue:
    made = book()
    cards = {c: line(c, {"wood": 1}) for c in standing}
    lines = {f"card:{c}": (replace(made.lines["card:shed"][0], id=f"name_{c}", text=f"name_{c}"),) for c in standing}
    doing = Screen("ui-words", "state:doing", made.screens[0].when, {"kind": "state", "text": "{person}: {job}"})
    return replace(made, cards={**made.cards, **cards}, lines={**made.lines, **lines}, screens=(*made.screens, doing))


def met(save: Save, *people: PersonId) -> Save:
    return replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset(people))))


def working(save: Save, who: PersonId, *cards: CardId) -> Save:
    mix = Mix(MixId(who), who, tuple(CardShare(c, 10_000 // len(cards)) for c in cards))
    economy = save.economy
    return replace(save, economy=replace(economy, mixes=(*economy.mixes, mix), days={**economy.days, who: Day(mix.id)}))


def away(save: Save, who: PersonId) -> Save:
    gone = CardState(ends=100, trip=Trip((who,), (), 0, 100, {}))
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, WALK: gone}))


def listed(save: Save, made: Catalogue) -> tuple[View, dict[PersonId, PersonView]]:
    got = view(save, made)
    assert leaks(got, save, made) == []
    return got, {p.person: p for p in got.people}


def test_whoever_is_met_and_in_town_is_listed_and_named():
    made = game()
    got, there = listed(met(begun(made), ANN, PLAYER), made)
    assert [*there] == [ANN]
    assert (there[ANN].place, there[ANN].crew, there[ANN].kept, there[ANN].doing) == (PlaceId("town"), None, None, None)
    assert got.names[Named.PERSON, ANN] == "a stranger"
    [wired] = wire_view(got).people
    assert (wired.name, wired.doing) == ("a stranger", None)


@pytest.mark.parametrize(("who", "gone"), [((), False), ((BOB,), True)])
def test_the_unmet_and_the_away_are_not_listed(who: tuple[PersonId, ...], gone: bool):
    made = game()
    save = met(begun(made), *who)
    _, there = listed(away(save, BOB) if gone else save, made)
    assert there == {}


def test_on_a_card_that_is_on_screen_it_says_who_and_what():
    made = game(DIG, SAW)
    got, there = listed(working(met(begun(made), ANN), ANN, DIG), made)
    assert DIG in {c.card for c in got.cards}
    assert there[ANN].doing == "a stranger: name_dig"
    assert wire_view(got).people[0].doing == "a stranger: name_dig"


def test_a_card_that_isnt_on_screen_is_not_named():
    """A scene nobody has read is up, and the card has never been looked at: it may be the scene's."""
    made = game(DIG, SAW)
    save = working(met(begun(made, unread=True), ANN), ANN, DIG)
    got, there = listed(save, made)
    assert DIG not in {c.card for c in got.cards} and there[ANN].doing is None
    looked = replace(save.page.looked, cards={DIG: CardLook(0, {}, False)})
    _, there = listed(replace(save, page=replace(save.page, looked=looked)), made)
    assert there[ANN].doing == "a stranger: name_dig"


def test_of_two_cards_the_one_on_screen_is_named():
    made = game(DIG, SAW)
    save = working(met(begun(made, unread=True), ANN), ANN, DIG, SAW)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, cards={DIG: CardLook(0, {}, False)})))
    _, there = listed(save, made)
    assert there[ANN].doing == "a stranger: name_dig"


@pytest.mark.parametrize("wrong", ["unmet", "somebody else's sentence", "a card off screen"])
def test_the_leak_check_sees_a_wrong_one(wrong: str):
    made = game(DIG, SAW)
    save = working(working(met(begun(made, unread=True), ANN, BOB), ANN, DIG), BOB, SAW)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, cards={SAW: CardLook(0, {}, False)})))
    got = view(save, made)
    ann, bob = got.people
    assert bob.doing is not None and leaks(got, save, made) == []
    bad = {"unmet": replace(ann, person=PLAYER), "somebody else's sentence": replace(ann, doing=bob.doing),
           "a card off screen": replace(ann, doing="a stranger: name_dig")}[wrong]
    assert leaks(replace(got, people=(bad, bob)), save, made) != []


def test_the_real_catalogue_has_the_sentence(made: Catalogue):
    """The made-up catalogues above write the word themselves, so only this one can tell its id."""
    save = random_save(made, 4, unread=False)
    got, there = listed(met(save, *made.people), made)
    assert got.cards and [p for p in there.values() if p.doing is not None]


def crewed(made: Catalogue, worded: bool) -> Catalogue:
    crew = Crew(HEARTH, ALWAYS, None, (Member(PersonTarget(ANN), ALWAYS),), None, (), StretchId("i-0"))
    word = (Screen("ui-words", "crew:hearth", ALWAYS, {"kind": "crew", "text": "The hearth crew"}),) if worded else ()
    return replace(made, crews=(crew,), screens=(*made.screens, *word))


@pytest.mark.parametrize(("worded", "crew"), [(True, HEARTH), (False, None)])
def test_a_crew_with_a_word_is_the_row_its_people_stand_under(worded: bool, crew: CrewId | None):
    made = crewed(game(), worded)
    got, there = listed(met(begun(made), ANN), made)
    assert there[ANN].crew == crew
    [wired] = wire_view(got).people
    assert (wired.in_crew and (wired.in_crew.id, wired.in_crew.name)) == (crew and ("hearth", "The hearth crew"))


def test_out_on_a_job_it_says_the_job():
    made = game(DIG)
    ways = replace(made.lines["card:shed"][0], id="name_walk", text="name_walk")
    made = replace(made, lines={**made.lines, "card:walk": (ways,)})
    save = met(begun(made), ANN)
    out = CardState(trip=Trip((ANN,), (), 0, 100, {}))
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, WALK: out}))
    _, there = listed(save, made)
    assert there[ANN].kept == "name_walk"


def test_in_bed_it_has_the_boards_word():
    made = game()
    words = Screen("ui-words", "state:cant_now", ALWAYS, {"kind": "state", "text": "Not now."})
    made = replace(made, screens=(*made.screens, words))
    save = met(begun(made), ANN)
    hurt = Hurt(ANN, EffectId("cut"), 0, 100, 100)
    _, there = listed(replace(save, economy=replace(save.economy, hurts=(hurt,))), made)
    assert there[ANN].kept == "Not now."


def test_the_real_catalogue_puts_people_in_crews(made: Catalogue):
    save = random_save(made, 4, unread=False)
    got, there = listed(met(save, *made.people), made)
    crews = {p.crew for p in there.values()} - {None}
    assert crews and all(got.names[Named.CREW, c] for c in crews if c)
    assert [p.in_crew.name for p in wire_view(got).people if p.in_crew]
