"""Engine.md, section 13, ruling 3: "a scene a finished card brings plays when the card finishes. Waiting scenes keep to the visit's
three." Here the card is one that a tap both starts and finishes."""
import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, BeatId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import SceneShown, Send
from ashfall_app.game.api import Done, act, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.story.small import beat, seen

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
    assert [ended.result.finish.card for ended in done.save.page.last.ended] == [CardId("stroll")]


def test_what_the_scene_opens_keeps_to_the_next_visit() -> None:
    save = tapped(HOUR, True).save
    read = act(save, MADE, HOUR, SceneShown(MET), save.actions)
    assert isinstance(read, Done) and unread(read.save) == []
    assert unread(visit(read.save, MADE, HOUR + 60, False).save) == []
    assert unread(visit(read.save, MADE, HOUR + 60, True).save) == [BeatId("later")]
