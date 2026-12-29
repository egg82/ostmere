"""Saves of the build before Next's entries had a count (train 72, 5cc142cdb), which its own code wrote. One is in the opening, with a tap under
way, a line's run half done, taps with `until` and a mix in Next. The other is just past it, with a tapped build under way, of which that build
kept no entry."""
import json
from functools import reduce
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import QueuedMix, QueuedRun, QueuedTap, StoreAt
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save, decode, encode
from tests.game.opening.player import catalogue
from tests.game.taps.test_tap_a_build import made as made
from tests.story.conftest import made as whole

__all__ = ["made", "whole"]
CAPTURED = Path(__file__).resolve().parent / "captured"
REST, WOOD, ROAST, STAND, FORAGE, TRACK = (CardId(c) for c in ("rest", "woodcutting", "roast_roots", "stand_up", "forage", "field_track"))
DAY = 86_400


def text(name: str) -> str:
    return (CAPTURED / f"f1-queue-{name}.json").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def opening() -> Catalogue:
    return catalogue()[0]


def on(save: Save, made: Catalogue, seconds: int) -> Save:
    return advance(save, made, save.economy.time + seconds).save


def test_the_queue_has_the_same_jobs_in_the_same_order_once_each() -> None:
    written = json.loads(text("opening"))["economy"]["orders"]["queue"]
    assert sum("until" in entry and "card" in entry for entry in written) == 5 and not any("times" in entry for entry in written)
    save = decode(text("opening"))
    mix = QueuedMix(MixId("q"), StoreAt(StoreId("dry_wood"), 7_200_000))
    assert save.economy.orders.queue == (QueuedTap(REST, began=0), QueuedRun(WOOD, done=1500), QueuedTap(ROAST), QueuedTap(STAND), mix,
                                         QueuedTap(REST), QueuedTap(STAND), QueuedRun(FORAGE))
    assert save.economy.days[PLAYER].tap == REST and decode(encode(save)) == save


def test_it_plays_on_for_a_day_and_each_job_is_done_as_often_as_it_was_asked(opening: Catalogue) -> None:
    """What can't be paid for is passed over and stays, as it did on that build."""
    save = decode(text("opening"))
    assert view(save, opening).queue.on == 0
    once, often = on(save, opening, DAY), reduce(lambda s, _: on(s, opening, DAY // 30), range(30), save)
    assert once.economy == often.economy and once.economy.orders.queue == (QueuedTap(ROAST),)
    done = [state_of(once.economy, card).stage - state_of(save.economy, card).stage for card in (REST, STAND, ROAST)]
    assert done == [2, 2, 0] and state_of(once.economy, FORAGE).stage == 1


def test_a_tapped_build_with_no_entry_keeps_the_hands_to_the_end_of_its_step(made: Catalogue) -> None:
    save = decode(text("past"))
    assert (save.economy.orders.queue, save.economy.days[PLAYER].tap) == ((), TRACK) and decode(encode(save)) == save
    soon, once = on(save, made, 60), on(save, made, DAY)
    assert soon.economy.days[PLAYER].tap == TRACK and view(soon, made).days[0].job == TRACK
    work = state_of(once.economy, TRACK).work
    assert once.economy.days[PLAYER].tap is None and work and work.start_value == 1_200_000
    assert once.economy == on(on(save, made, DAY // 2), made, DAY // 2).economy
