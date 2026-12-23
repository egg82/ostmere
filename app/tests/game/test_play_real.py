"""The first two days on the real sheets, looked in on each morning and evening, and the same cut at instants of its own."""
import random

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import MixId
from ashfall_app.game.actions import Action, GiveAnswer, Refusal, RunMix, SaveMix, SceneShown, Send
from ashfall_app.game.api import act, advance, new_save, visit
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import DAY, HOUR
from tests.story.conftest import made

__all__ = ["made"]
FIRST = 20 * HOUR
END = 2 * DAY
LOOKS = [at + day * DAY for day in range(2) for at in (HOUR, 12 * HOUR)]


def did(save: Save, made: Catalogue, now: int, action: Action) -> Save:
    got = act(save, made, now, action, save.actions)
    return save if isinstance(got, Refusal) else got.save


def looked_in(save: Save, made: Catalogue, now: int) -> Save:
    """Every scene is read, every question gets its first answer, and the first card that is open gets the whole day."""
    save = visit(save, made, now, True).save
    for scene in save.story.unshown:
        save = did(save, made, now, SceneShown(scene.beat))
    for asked in tuple(save.story.asked):
        save = did(save, made, now, GiveAnswer(asked, made.questions[asked].answers[0].id))
    for card in (c for c in made.cards.values() if c.stretch in save.story.opened and c.stages is not None):
        after = did(save, made, now, SaveMix(MixId("m"), (CardShare(card.id, 10_000),), "m"))
        if after is not save:
            after = did(after, made, now, Send(card.id, ()))
            return did(after, made, now, RunMix(PLAYER, MixId("m")))
    return save


def played(made: Catalogue, cuts: list[int]) -> Save:
    save = new_save(made, 11, FIRST)
    for now in sorted({*LOOKS, *cuts}):
        save = looked_in(save, made, now) if now in LOOKS else advance(save, made, now).save
    return save


@pytest.fixture(scope="module")
def whole(made: Catalogue) -> Save:
    return played(made, [END])


@pytest.fixture(scope="module")
def cut(made: Catalogue) -> Save:
    return played(made, [*random.Random(5).sample(range(1, END), 8), END])


def test_the_first_days_are_played(whole: Save) -> None:
    assert (whole.calendar.dawns, whole.calendar.visits, whole.calendar.visited_days) == (2, 4, (0, 1))
    assert whole.story.seen and whole.story.answered and any(c.stage for c in whole.economy.cards.values())


def test_the_first_days_are_the_same_wherever_they_are_cut(whole: Save, cut: Save) -> None:
    assert encode(cut) == encode(whole) and decode(encode(whole)) == whole
