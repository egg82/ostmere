"""Who is named (SC52, ruling 521): whoever was in a scene that has been read, has said a line, or was drawn in the town's picture. Being in
town isn't enough."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, PersonId
from ashfall_app.design.records import Slot
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId, LineKey, OfferId
from ashfall_app.game.api import act, look, party, view, visit
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.page import CardLook, Ended, LastVisit, Look, replied
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.show.party import Party
from ashfall_app.game.work import Named
from ashfall_app.story.state import Asked, Finish, Result, Said, Scene, Since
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


def test_a_party_that_goes_by_itself_names_only_whom_the_player_has_met():
    """Ruling 549: it goes all the same."""
    made = game()
    walk = made.cards[WALK]
    assert isinstance(walk.doer, ByParty)
    made = replace(made, cards={**made.cards, WALK: replace(walk, doer=replace(walk.doer, waits=small.flag("met")))})
    save = begun(made)
    for now, people in ((save, ()), (scene_read(save), (BOB,))):
        [goes] = [c.if_empty for c in view(now, made).cards if c.card == WALK]
        assert goes is not None and goes.people == people and ((Named.PERSON, "bob") in goes.names) is bool(people)


def test_a_refusal_names_nobody_who_isnt_met():
    made = game()
    save = begun(made)
    save = replace(save, economy=replace(save.economy, cards={CardId("hunt"): CardState(0, trip=Trip((BOB,), (), 0, 90, {}))}))
    for now, met in ((save, False), (scene_read(save), True)):
        got = act(now, made, now.economy.time, Send(WALK, (BOB,)), now.actions)
        assert isinstance(got, Refusal) and got.why is (Why.BUSY if met else Why.PARTY_SIZE)
        assert [p for p, _ in got.people] == ([BOB] if met else [])


CHAT = Said(LineKey("chat"), "Hello.", 0)
SHOWN = frozenset({CHAT.line})


def quiet() -> Catalogue:
    """No visit says `chat` or plays a scene by itself, and Bob is in none."""
    made = book()
    beats = {BeatId("B1"): replace(small.beat("B1"), when=small.flag("met"))}
    return replace(made, beats=beats, lines={**{k: v for k, v in made.lines.items() if k != Slot.CHATTER}, "said": made.lines[Slot.CHATTER]})


def came_home(save: Save) -> Save:
    return replace(save, page=replace(save.page, last=LastVisit(coming_home=(CHAT,)), unheard=SHOWN))


def job_ended(save: Save) -> Save:
    return ended(save, None)


def ended(save: Save, after: BeatId | None) -> Save:
    finish = Finish(WALK, 0, None, 0)
    return replace(save, page=replace(save.page, last=LastVisit(ended=(Ended(Result(finish, (CHAT,), after), ()),))))


def answered(save: Save) -> Save:
    return replace(save, page=replied(save.page, (CHAT,)))


def later(save: Save, made: Catalogue, visits: int = 2) -> Save:
    """After so many more visits, the save written and read again after each."""
    for _ in range(visits):
        got = visit(save, made, save.economy.time + 2 * 3600, True)
        assert got.opened
        save = decode(encode(got.save))
    return save


@pytest.mark.parametrize("before", [came_home, job_ended, answered])
def test_once_met_always_met(before: Callable[[Save], Save]):
    """Ruling 549: by a coming home, a job's end or a reply, none of which the story keeps as said."""
    made = quiet()
    said_ = before(begun(made))
    save = look(said_, made, said_.economy.time, Look(), frozenset(), SHOWN)
    after = later(save, made)
    assert CHAT.line not in after.story.said and CHAT not in (*after.page.last.coming_home, *after.page.last.talk) and not after.page.last.ended
    assert (Named.PERSON, "bob") in view(after, made).names and BOB in may(after, made).people


def test_a_coming_home_that_was_never_shown_meets_nobody():
    """A newer one takes its place before the page has said that it showed it."""
    made = quiet()
    after = visit(came_home(begun(made)), made, 9 * 24 * 3600, True).save
    assert after.page.last.coming_home and CHAT not in after.page.last.coming_home
    assert BOB not in after.page.looked.people and (Named.PERSON, "bob") not in view(after, made).names


def test_a_jobs_end_behind_an_unread_scene_meets_nobody():
    made = quiet()
    save = ended(waiting(begun(made), "B1"), BeatId("B1"))
    after = later(save, made)
    assert not after.page.last.ended and BOB not in after.page.looked.people and BOB not in may(after, made).people


def test_a_scene_that_comes_after_a_reply_leaves_its_speaker_met():
    """The reply was on screen before the scene, which now holds back what the visit says."""
    made = quiet()
    said_ = answered(begun(made))
    save = look(said_, made, said_.economy.time, Look(), frozenset(), SHOWN)
    after = waiting(visit(save, made, save.economy.time, False).save, "B1")
    assert CHAT in after.page.last.talk and (Named.PERSON, "bob") in view(after, made).names


def test_whoever_asks_is_met_once_the_question_is_opened():
    """Ruling 549: while it is only in the list, its asker isn't named, there or anywhere."""
    made, ash = quiet(), OfferId("o_ash")
    made = replace(made, questions={ash: replace(made.questions[ash], who=(BOB,))})
    save = begun(made)
    save = replace(save, story=replace(save.story, asked={ash: Asked(Since(0, 1))}))
    opened = look(save, made, save.economy.time, Look(questions=frozenset({ash})), frozenset())
    for now, asks in ((save, ()), (opened, (BOB,)), (drawn_before(save), (BOB,)), (later(opened, made), (BOB,))):
        got = view(now, made)
        [question] = got.questions
        assert leaks(got, now, made) == [] and (BOB in may(now, made).people) is bool(asks)
        assert question.asks == asks and ((Named.PERSON, "bob") in got.names) is bool(asks)


@pytest.mark.parametrize(("line", "met"), [(nothing, False), (line_said, True)], ids=["only-heard", "spoke"])
def test_whom_a_read_scene_only_hears_is_met_by_a_line_of_theirs_alone(line: Callable[[Save], Save], met: bool):
    made = game()
    made = replace(made, beats={**made.beats, BeatId("B2"): replace(made.beats[BeatId("B2")], heard=(BOB,))})
    save = line(scene_read(begun(made)))
    got = view(save, made)
    assert (BOB in may(save, made).people) is met and ((Named.PERSON, "bob") in got.names) is met and leaks(got, save, made) == []
