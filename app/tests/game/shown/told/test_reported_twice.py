"""The page sends a report again until it is confirmed, so one that had arrived must change nothing the second time (SC54)."""
from dataclasses import replace

from ashfall_app.design.ids import BeatId
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.actions import Refusal, SceneShown, Why
from ashfall_app.game.api import act, look
from ashfall_app.game.page import LastVisit, Look, Page
from ashfall_app.story.state import Said
from tests.game.shown.test_view_small import begun, book

CHAT = LineKey("chat")


def test_lines_reported_again_change_nothing() -> None:
    made = book()
    save = replace(begun(made), page=Page(last=LastVisit(talk=(Said(CHAT, "Hello.", 0),)), unseen=frozenset({CHAT})))
    once = look(save, made, 1, Look(), frozenset(), frozenset({CHAT}))
    assert once != save
    assert look(once, made, 2, Look(), frozenset(), frozenset({CHAT})) == once


def test_a_scenes_end_reported_again_is_refused_as_gone_and_changes_nothing() -> None:
    made = book()
    save = begun(made, unread=True)
    done = act(save, made, 1, SceneShown(BeatId("B1")), save.actions)
    assert not isinstance(done, Refusal)
    again = act(done.save, made, 2, SceneShown(BeatId("B1")), done.save.actions)
    assert isinstance(again, Refusal) and again.why is Why.GONE
