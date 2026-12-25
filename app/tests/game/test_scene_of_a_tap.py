"""Engine.md, section 13, ruling 3: "a scene a finished card brings plays when the card finishes. Waiting scenes keep to the visit's
three." Here the card is one that a tap both starts and finishes."""
import json
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, BeatId
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.actions import SceneShown, Send
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.page import Ended, LastVisit, told
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.state import Finish, Result, Said, Scene
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.story.small import beat, line, seen

MADE = book(job("stroll", 0, doer=ByCrew(PersonTarget(PLAYER)), stages=1),
            beats=(beat("met", stage=("stroll", 1)), beat("later", when=seen("met"))))
MET, STROLL = BeatId("met"), Send(CardId("stroll"), ())


def tapped(now: int, opened: bool) -> Done:
    save = visit(start(MADE), MADE, HOUR, True).save
    if not opened:
        save = visit(save, MADE, now, False).save
    got = act(save, MADE, now, STROLL, save.actions)
    assert isinstance(got, Done)
    return got


def unread(save: Save) -> list[BeatId]:
    return [scene.beat for scene in save.story.unshown]


@pytest.mark.parametrize(("now", "opened"), [(HOUR, True), (HOUR + 60, True), (HOUR + 60, False)])
def test_the_answer_to_the_tap_has_the_scene(now: int, opened: bool) -> None:
    done = tapped(now, opened)
    assert [scene.beat for scene in done.scenes] == [MET] and unread(done.save) == [MET]
    assert [ended.result.finish.card for ended in done.save.page.last.ended if isinstance(ended.result, Result)] == [CardId("stroll")]


def test_what_the_scene_opens_keeps_to_the_next_visit() -> None:
    save = tapped(HOUR, True).save
    read = act(save, MADE, HOUR, SceneShown(MET), save.actions)
    assert isinstance(read, Done) and unread(read.save) == []
    assert unread(visit(read.save, MADE, HOUR + 60, False).save) == []
    assert unread(visit(read.save, MADE, HOUR + 60, True).save) == [BeatId("later")]


# Ruling 559: in the opening the top of Work says whichever came last.
WHO = {"n1": "telling", "n2": "ann", "w1": "bob", "w2": "bob", "late": "ann", "mute": "ann"}
PAGES = (Screen("screen", "season_card", ALWAYS, {}), Screen("pages", "town", ALWAYS, {"name": "the town"}))
TOLD = replace(MADE, screens=PAGES, beats={**MADE.beats, **{BeatId(b): beat(b, when=seen(b)) for b in ("one", "two")}}, lines={"x": tuple(line(name, "x", who=who) for name, who in WHO.items())})


def said(*names: str) -> tuple[Said, ...]:
    return tuple(Said(LineKey(n), "" if n == "mute" else f"words {n}", 0) for n in names)


def finished(save: Save, *words: str, at: int = 5) -> Save:
    """A card finishes with these words, told as a visit tells it."""
    result = Result(Finish(CardId("stroll"), 1, None, at), said(*words))
    return replace(save, page=told(save.page, False, LastVisit(ended=(Ended(result, ()),))))


def waiting(save: Save, name: str, *words: str) -> Save:
    return replace(save, story=replace(save.story, unshown=(*save.story.unshown, Scene(BeatId(name), said(*words)))))


def go_on(save: Save, name: str) -> Save:
    got = act(save, TOLD, HOUR, SceneShown(BeatId(name)), save.actions)
    assert isinstance(got, Done)
    return got.save


def top(save: Save) -> list[str]:
    """What stands at the top of Work: the scene's line, or what cards said that nothing has taken the place of."""
    got = view(save, TOLD)
    return [got.top_line.text] if got.top_line else [x.text for e in got.ended if not e.replaced for x in e.lines]


def fresh() -> Save:
    return visit(start(MADE), MADE, HOUR, True).save


def test_after_go_on_the_top_holds_the_scenes_last_line_and_only_that_one() -> None:
    save = go_on(waiting(finished(fresh(), "w1"), "one", "n1", "n2"), "one")
    got = view(save, TOLD).top_line
    assert top(save) == ["words n2"] and got is not None and (got.person, bool(got.name)) == ("ann", True)
    telling = view(go_on(waiting(save, "two", "n2", "n1"), "two"), TOLD).top_line
    assert telling is not None and (telling.text, telling.person, telling.name, telling.face) == ("words n1", None, None, None)


def test_a_cards_words_take_the_scenes_place_and_the_next_scene_theirs_and_nothing_older_comes_back() -> None:
    save = go_on(waiting(finished(fresh(), "w1"), "one", "n1"), "one")
    save = finished(save, "w2")
    assert top(save) == ["words w2"]
    save = go_on(waiting(save, "two", "n2"), "two")
    assert top(save) == ["words n2"]
    assert top(replace(save, page=told(save.page, True, LastVisit()))) == ["words n2"]


def test_an_unread_scenes_line_is_never_there_before_it_is_read() -> None:
    save = waiting(finished(fresh(), "w1"), "one", "n1")
    assert top(save) == ["words w1"]


def test_a_card_that_ended_after_the_scene_came_last() -> None:
    save = waiting(finished(finished(fresh(), "w1"), "late", at=7), "one", "n1")
    save = replace(save, page=replace(save.page, happened={BeatId("one"): 6}))
    assert top(go_on(save, "one")) == ["words late"]


def test_a_scene_or_a_card_with_no_words_changes_nothing() -> None:
    save = go_on(waiting(finished(fresh(), "w1"), "one", "n1"), "one")
    assert top(finished(save)) == ["words n1"] and top(finished(save, "mute")) == ["words n1"]
    assert top(go_on(waiting(save, "two", "mute"), "two")) == ["words n1"]
    cards = finished(fresh(), "w1")
    assert top(go_on(waiting(cards, "two", "mute"), "two")) == ["words w1"]


def test_it_holds_after_the_page_is_loaded_again() -> None:
    save = go_on(waiting(finished(fresh(), "w1"), "one", "n1"), "one")
    assert top(decode(encode(save))) == ["words n1"]


def older(doc: str) -> str:
    was = json.loads(doc)
    del was["page"]["top_line"]
    for ended in was["page"]["last"]["ended"]:
        del ended["replaced"]
    return json.dumps(was)


def test_an_older_save_loads_with_nothing_of_a_scene_at_the_top() -> None:
    save = finished(fresh(), "w1")
    assert decode(older(encode(save))) == save and top(decode(older(encode(save)))) == ["words w1"]
