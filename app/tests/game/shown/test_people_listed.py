"""The town's list of people (ruling 522): whoever is met and in town now, the player left out. `doing` is the whole sentence, and names a card
only where that card is on screen."""
from dataclasses import replace

import json
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import CrewId, PersonId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardShare, CardState, Day, Mix, Trip
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, RunMix, SaveMix, SetRules
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.drawn import PersonView
from ashfall_app.game.page import CardLook
from ashfall_app.game.save import Save, decode
from ashfall_app.game.screen import View
from tests.economy.small import line
from tests.game.shown.leaks import leaks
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


@pytest.mark.parametrize(("who", "gone"), [((), False), ((BOB,), True)])
def test_the_unmet_and_the_away_are_not_listed(who: tuple[PersonId, ...], gone: bool):
    made = game()
    save = met(begun(made), *who)
    _, there = listed(away(save, BOB) if gone else save, made)
    assert there == {}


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
