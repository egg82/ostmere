"""Who is named (SC52, ruling 521): whoever was in a scene that has been read, has said a line, or was drawn in the town's picture. Being in
town isn't enough."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, PersonId
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.api import act, party, view
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.page import CardLook, LastVisit
from ashfall_app.game.save import Save
from ashfall_app.game.show.party import Party
from ashfall_app.game.work import Named
from ashfall_app.story.state import Said, Scene, Since
from tests.game.shown.leaks import leaks, may
from tests.game.shown.test_view_small import begun, book
from tests.story import small

ANN, BOB, WALK = PersonId("ann"), PersonId("bob"), CardId("walk")


def game() -> Catalogue:
    """Bob is in B2 and says `chat`, and goes on the walk when nobody is sent. Nothing draws him."""
    made = book()
    return replace(made, beats={**made.beats, BeatId("B2"): replace(small.beat("B2"), who=(BOB,))})


def scene_read(save: Save) -> Save:
    return replace(save, story=replace(save.story, seen={BeatId("B2"): Since(0, 1)}))


def line_said(save: Save) -> Save:
    return replace(save, story=replace(save.story, said=frozenset({LineKey("chat")})))


def line_on_screen(save: Save) -> Save:
    return replace(save, page=replace(save.page, last=LastVisit(talk=(Said(LineKey("chat"), "Hello.", 0),))))


def drawn_before(save: Save) -> Save:
    return replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset({BOB}))))


def nothing(save: Save) -> Save:
    return save


def waiting(save: Save, beat: str) -> Save:
    """A scene is on screen that nobody has read. The walk's card has been looked at, so it stays."""
    looked = replace(save.page.looked, cards={WALK: CardLook(0, {}, False)})
    scene = Scene(BeatId(beat), (Said(LineKey("scene_line"), "Hello.", 0),))
    return replace(save, story=replace(save.story, unshown=(scene,)), page=replace(save.page, looked=looked))


def scene_waiting(save: Save) -> Save:
    return waiting(scene_read(save), "B2")


def line_waiting(save: Save) -> Save:
    """The scene on screen comes first, and the line after it."""
    return waiting(line_on_screen(line_said(save)), "B1")


@pytest.mark.parametrize(("before", "met"), [
    (scene_read, True), (line_said, True), (line_on_screen, True), (drawn_before, True), (nothing, False), (scene_waiting, False), (line_waiting, False)])
def test_somebody_in_town_is_named_once_they_are_met(before: Callable[[Save], Save], met: bool):
    made = game()
    save = before(begun(made))
    got = view(save, made)
    assert WALK in {c.card for c in got.cards}, "or nothing here could name him"
    assert (BOB in may(save, made).people) is met, "worked out apart from the view"
    assert ((Named.PERSON, "bob") in got.names) is met and leaks(got, save, made) == []
    assert any(BOB in c.usual for c in got.cards) is met


def test_a_party_counts_whoever_isnt_met_and_names_only_the_others():
    made = game()
    save = begun(made)
    for now, met in ((save, False), (scene_read(save), True)):
        got = party(now, made, WALK, ())
        assert isinstance(got, Party)
        assert (BOB in (*got.people, *(p for p, _ in got.others))) is met and ((Named.PERSON, "bob") in got.names) is met


def test_a_refusal_names_nobody_who_isnt_met():
    made = game()
    save = begun(made)
    save = replace(save, economy=replace(save.economy, cards={CardId("hunt"): CardState(0, trip=Trip((BOB,), (), 0, 90, {}))}))
    for now, met in ((save, False), (scene_read(save), True)):
        got = act(now, made, now.economy.time, Send(WALK, (BOB,)), now.actions)
        assert isinstance(got, Refusal) and got.why is (Why.BUSY if met else Why.PARTY_SIZE)
        assert [p for p, _ in got.people] == ([BOB] if met else [])
