"""The town's list of people (ruling 522): whoever is met and in town now, the player left out. `doing` is the whole sentence, and names a card
only where that card is on screen."""
from dataclasses import replace

import json
from pathlib import Path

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
from ashfall_app.game.actions import Action, RunMix, SaveMix, SetRules
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.drawn import PersonView
from ashfall_app.game.page import CardLook
from ashfall_app.game.save import Save, decode
from ashfall_app.game.screen import View
from ashfall_app.game.work import Named
from tests.economy.small import line
from tests.game.shown.leaks import leaks
from tests.game.shown.random_saves import random_save
from tests.game.shown.test_view_small import begun, book
from tests.story.conftest import made

__all__ = ["made"]

LATE = Path(__file__).parents[1] / "opening" / "late" / "late.jsonl"
N1, FORAGE, CUT = CrewId("n1"), CardId("n1_forage"), CardId("n1_cut")

ANN, BOB, PLAYER = PersonId("ann"), PersonId("bob"), PersonId("player")
DIG, SAW, WALK = CardId("dig"), CardId("saw"), CardId("walk")
HEARTH = CrewId("hearth")


def game(*standing: CardId) -> Catalogue:
    made = book()
    cards = {c: line(c, {"wood": 1}) for c in standing}
    lines = {f"card:{c}": (replace(made.lines["card:shed"][0], id=f"name_{c}", text=f"name_{c}"),) for c in standing}
    doing = Screen("ui-words", "state:doing", made.screens[0].when, {"kind": "state", "text": "{person}: {job}"})
    at_work = Screen("ui-words", "state:at_work", made.screens[0].when, {"kind": "state", "text": "at work"})
    return replace(made, cards={**made.cards, **cards}, lines={**made.lines, **lines}, screens=(*made.screens, doing, at_work))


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
    assert (there[ANN].doing, there[ANN].card) == ("a stranger: name_dig", DIG)
    assert wire_view(got).people[0].doing == "a stranger: name_dig"


def test_a_card_that_isnt_on_screen_is_not_named():
    """A scene nobody has read is up, and the card has never been looked at: it may be the scene's."""
    made = game(DIG, SAW)
    save = working(met(begun(made, unread=True), ANN), ANN, DIG)
    got, there = listed(save, made)
    assert DIG not in {c.card for c in got.cards}
    assert (there[ANN].doing, there[ANN].card) == ("a stranger: at work", None)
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


def test_whoever_is_on_nothing_is_said_to_be_idle():
    made = game()
    idle = Screen("ui-words", "state:idle", ALWAYS, {"kind": "state", "text": "idle"})
    made = replace(made, screens=(*made.screens, idle))
    _, there = listed(met(begun(made), ANN), made)
    assert there[ANN].doing == "a stranger: idle"


def late(made: Catalogue, n: int, unset: bool = False) -> Save:
    """A save that the opening's play kept, brought up to now. `unset`: with nobody's day set but the player's."""
    save = decode(json.dumps(json.loads(LATE.read_text(encoding="utf-8").splitlines()[n])["save"]))
    if unset:
        save = replace(save, economy=replace(save.economy, days={PLAYER: save.economy.days[PLAYER]}))
    return visit(save, made, max(save.economy.time, save.calendar.last_seen), False).save


def done(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def parts(save: Save, who: CrewId) -> list[tuple[CardId, int]]:
    mix = next(m for m in save.economy.mixes if m.id == save.economy.days[who].active)
    return [(p.card, p.share_bp) for p in mix.parts if isinstance(p, CardShare)]


@pytest.fixture(scope="module")
def nothing_set(made: Catalogue) -> Save:
    """A town past the beat, where nobody had set her a day."""
    return late(made, 2, unset=True)


def test_a_town_past_the_beat_with_nothing_set_for_her_starts_her_on_one_job(nothing_set: Save):
    assert parts(nothing_set, N1) == [(FORAGE, 10_000)]


@pytest.fixture(scope="module")
def set_for_her(made: Catalogue, nothing_set: Save) -> Save:
    mine = MixId("hers")
    return done(done(nothing_set, made, SaveMix(mine, (CardShare(CUT, 10_000),), "hers")), made, RunMix(N1, mine))


@pytest.mark.parametrize("ruled", [False, True])
def test_what_is_set_for_her_after_stays(made: Catalogue, set_for_her: Save, ruled: bool):
    save = done(set_for_her, made, SetRules(N1, ())) if ruled else set_for_her
    save = visit(save, made, save.economy.time + 600, False).save
    assert parts(save, N1) == [(CUT, 10_000)]


def test_a_day_that_was_set_before_is_left_as_it_was(made: Catalogue):
    kept = decode(json.dumps(json.loads(LATE.read_text(encoding="utf-8").splitlines()[2])["save"]))
    assert late(made, 2).economy.days[N1] == kept.economy.days[N1]


def test_before_the_beat_she_has_no_day(made: Catalogue):
    assert N1 not in late(made, 0).economy.days


def nobody_is_bare(made: Catalogue, save: Save) -> None:
    assert [p.person for p in view(save, made).people if p.doing is None and p.kept is None] == []


@pytest.mark.parametrize("n", range(4))
def test_in_a_played_save_nobody_in_town_is_without_words(made: Catalogue, n: int):
    nobody_is_bare(made, late(made, n))


@pytest.mark.parametrize("seed", range(20))
def test_in_any_town_nobody_is_without_words(made: Catalogue, seed: int):
    nobody_is_bare(made, met(random_save(made, seed, unread=False), *made.people))
