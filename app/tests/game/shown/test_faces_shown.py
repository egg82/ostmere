"""Whose face a line has (SC10, SC48): a person's, as they look when it is said. `telling` and `journal` have none."""
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Condition
from ashfall_app.design.ids import BeatId, PersonId
from ashfall_app.design.records import Screen, Slot
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.api import view
from ashfall_app.game.page import LastVisit
from ashfall_app.game.told import Voice
from ashfall_app.game.town.figures import face_of
from ashfall_app.game.visits import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.story.state import Said, Scene
from tests.game.shown.random_saves import random_save
from tests.story import small
from tests.story.conftest import made

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools" / "scene"))
from pieces import build, faces   # tools/scene, on the path from the line above

__all__ = ["made"]


def person(name: str, when: Condition = ALWAYS, **fields: object) -> Screen:
    return Screen("people", name, when, fields)


def book() -> Catalogue:
    """Ann looks different once `met`, which a line in the middle of her scene sets. Bob is only ever drawn as the porter,
    and his first record draws nobody. Cid has no figure at all."""
    lines = (small.line("before", "B1", 1, who="ann"), small.line("gives", "B1", 2, who="ann", sets=small.sets(met=True)),
             small.line("tells", "B1", 3), small.line("writes", "B1", 4, who="journal"),
             small.line("bobs", Slot.CHATTER, 1, who="bob"), small.line("cids", Slot.CHATTER, 2, who="cid"), small.line("anns", Slot.CHATTER, 3, who="ann"))
    made = small.catalogue(beats=(small.beat("B1"),), lines=lines, states=(small.state("met"),))
    people = (person("ann", small.flag("met"), piece="ann_older"), person("ann"), person("bob"), person("bob", small.flag("met"), piece="porter"), person("cid"))
    drawn = tuple(Screen("poses", piece, ALWAYS, {"pose": "standing", "state": "standing_front"}) for piece in ("ann", "ann_older", "porter"))
    pages = (Screen("pages", "town", ALWAYS, {"name": "the town"}),)
    return replace(made, screens=(*made.screens, *people, *drawn, *pages), people={PersonId(p): (Case(ALWAYS, True),) for p in ("player", "ann", "bob", "cid")})


def said(*lines: str) -> tuple[Said, ...]:
    return tuple(Said(LineKey(name), name, 0) for name in lines)


def test_a_look_that_changes_in_a_scene_changes_at_its_line_and_only_a_person_has_a_face():
    made = book()
    save = small.new(made)
    save = replace(save, story=replace(save.story, unshown=(Scene(BeatId("B1"), said("before", "gives", "tells", "writes"), {}),)))
    got = view(save, made).scene
    assert got is not None
    assert [(x.voice, x.face) for x in got.lines] == [
        (Voice.PERSON, "ann"), (Voice.PERSON, "ann_older"), (Voice.TELLING, None), (Voice.JOURNAL, None)]


def test_talk_has_the_face_its_speaker_is_drawn_with():
    made = book()
    save = small.new(made)
    save = replace(save, page=replace(save.page, last=LastVisit(talk=said("bobs", "cids", "anns"))))
    assert [(x.person, x.face) for x in view(save, made).talk] == [("bob", "porter"), ("cid", None), ("ann", "ann")]


@pytest.mark.parametrize("seed", range(4))
def test_everybody_who_says_a_line_has_a_made_face_and_it_is_who_the_picture_shows(made: Catalogue, seed: int) -> None:
    save = random_save(made, seed, unread=False)
    facts, cut = facts_of(save, made, Seam()), set(faces.wanted({r["id"] for r in build.rows()}))
    drawn = {s.id for s in made.screens if s.kind == "poses"}
    speakers = {PersonId(line.who) for lines in made.lines.values() for line in lines if line.who not in ("telling", "journal")}
    now = {who: face_of(who, [s for s in made.screens if (s.kind, s.id) == ("people", who)], drawn, facts) for who in speakers}
    assert len(now) > 60 and {who: face for who, face in now.items() if face not in cut} == {}
    picture = view(save, made).picture
    shown = {f.person: f.sprite for f in picture.figures if f.person in now} if picture else {}
    assert shown and shown == {who: now[who] for who in shown}
