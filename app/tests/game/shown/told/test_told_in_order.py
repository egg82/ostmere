"""What a visit tells is in the order it happened, and at one instant a job's words are before a scene. The wall's stages are done at 5
and at 8 hours."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Op
from ashfall_app.design.records import Beat, OnInstant, Screen
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.actions import SceneShown
from ashfall_app.game.api import Done, act, look, recorded, view, visit
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.show.happened.record import Kept
from tests.economy.small import HOUR
from tests.game.joined import book, start
from tests.story.small import beat, line

LATE = 9 * HOUR


def built(stage: int) -> Condition:
    return Atom(Fact.STAGE, "wall", Op.AT_LEAST, stage)


def lands(name: str, when: Condition) -> Beat:
    return replace(beat(name, when), lands=OnInstant())


def made(*beats: Beat) -> Catalogue:
    got = book(beats=beats)
    words = {f"wall@{n}": (line(f"w{n}", f"wall@{n}"),) for n in (1, 2)}
    return replace(got, screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),), lines={**got.lines, **{b.id: (line(f"s_{b.id}", str(b.id)),) for b in beats}, **words})


def told(save: Save, book: Catalogue, now: int = LATE) -> tuple[list[str], list[Kept]]:
    """What a page puts on screen, that tells jobs' words and then the scene, and goes on to the next answer; and what the record keeps."""
    out, kept, more = list[str](), list[Kept](), False
    while True:
        got = view(decode(encode(save)), book)
        words = [x.line for e in got.ended if e.unheard for x in e.lines]
        assert not more or words or got.scene, "nothing came after it"
        out += words
        save = look(save, book, now, Look(), frozenset(), frozenset(LineKey(w) for w in words))
        save, heard = recorded(save, book)
        kept += heard
        if got.scene is None:
            return out, kept
        out += [x.line for x in got.scene.lines]
        more = got.scene.more
        done = act(save, book, now, SceneShown(got.scene.beat), save.actions)
        assert isinstance(done, Done)
        save = done.save
        kept += done.said


STAGE_1, STAGE_2 = beat("one", stage=("wall", 1)), beat("two", stage=("wall", 2))


@pytest.mark.parametrize(("beats", "order"), [
    ((STAGE_1,), ["w1", "s_one", "w2"]),
    ((STAGE_2,), ["w1", "w2", "s_two"]),
    ((STAGE_2, STAGE_1), ["w1", "s_one", "w2", "s_two"]),
    ((lands("now", built(1)),), ["w1", "s_now", "w2"]),
    ((lands("now", built(2)), STAGE_1), ["w1", "s_one", "w2", "s_now"]),
    ((beat("waits"), STAGE_1), ["w1", "s_one", "w2", "s_waits"]),
])
def test_all_is_told_as_it_happened_and_once(beats: tuple[Beat, ...], order: list[str]) -> None:
    book = made(*beats)
    got, kept = told(visit(start(book), book, LATE, True).save, book)
    assert got == order
    assert [k.line.line for k in kept] == order, "and so is the record of it"


def test_a_scene_from_before_the_page_kept_its_time_comes_after_the_stage_that_brought_it() -> None:
    book = made(STAGE_1)
    save = visit(start(book), book, LATE, True).save
    save = replace(save, page=replace(save.page, happened={}))
    assert told(visit(save, book, LATE, False).save, book)[0] == ["w1", "s_one", "w2"]


def test_a_scene_says_whether_anything_is_told_after_it() -> None:
    for beats, more in (((STAGE_1,), True), ((STAGE_2,), False), ((STAGE_2, beat("waits")), True)):
        book = made(*beats)
        got = view(visit(start(book), book, LATE, True).save, book).scene
        assert got is not None and got.more is more
