"""The last stretch the app opens (EN159): one setting, and no stretch after it opens whatever its `opens` says."""
import json
from dataclasses import replace

import pytest

from ashfall_app import catalogue_file
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Not
from ashfall_app.design.ids import PersonId, StretchId
from ashfall_app.design.records import Screen, Slot, Stretch
from ashfall_app.game.api import look as looked
from ashfall_app.game.api import view
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save, decode, encode
from tests.story.small import ONE_ID, TWO_ID, beat, catalogue, line, look, new, seen

THREE_ID, FOUR_ID = StretchId("three"), StretchId("four")


def opened(name: str) -> Condition:
    return Atom(Fact.OPENED, name)


def book(edge: StretchId | None, two_ends: Condition | None = None) -> Catalogue:
    """Each stretch after the first opens once the scene of the one before has been told, but the second, which opens at once."""
    beats = (beat("a"), beat("b", opened("two"), stretch=TWO_ID), beat("c", opened("three"), stretch=THREE_ID),
             beat("d", opened("four"), stretch=FOUR_ID))
    stretches = (Stretch(ONE_ID, 0, 1, ALWAYS, seen("a")), Stretch(TWO_ID, 1, 1, ALWAYS, two_ends or seen("b")),
                 Stretch(THREE_ID, 2, 1, seen("b"), seen("c")), Stretch(FOUR_ID, 3, 1, seen("c"), seen("d")))
    return replace(catalogue(beats), stretches=stretches, edge=edge)


def after(save: Save, edge: StretchId | None, visits: int = 4) -> Save:
    for _ in range(visits):
        save = look(save, book(edge), 1).save
    return save


def counted(save: Save) -> object:
    """All of the story but the days it has counted."""
    s = save.story
    return s.opened, s.ended, set(s.seen), s.states, s.fixed, set(s.asked), s.said, s.dropped


def test_en159_the_next_stretch_stays_shut_though_its_opens_holds() -> None:
    save = after(new(book(ONE_ID)), ONE_ID)
    assert (save.story.opened, save.story.ended, set(save.story.seen)) == ({ONE_ID}, {ONE_ID}, {"a"})


def test_en159_a_stretch_after_the_next_one_does_not_open_past_it() -> None:
    """The third's `opens` is asked of a save that has seen what it asks for, two stretches past the edge."""
    save = new(book(ONE_ID))
    save = replace(save, story=replace(save.story, seen={"b": save.story.since["start"]}))
    assert after(save, ONE_ID).story.opened == {ONE_ID}


@pytest.mark.parametrize("moved", [TWO_ID, FOUR_ID, None], ids=["by_one", "by_several", "to_none"])
def test_en159_a_save_that_waited_goes_on_by_itself_when_the_edge_moves(moved: StretchId | None) -> None:
    waited = after(new(book(ONE_ID)), ONE_ID)
    went = after(waited, moved)
    never = after(new(book(moved)), moved)
    assert counted(went) == counted(never)
    assert went.story.opened > waited.story.opened


def test_en159_a_stretch_opened_before_the_edge_moved_back_stays_open_and_ends() -> None:
    held_up = look(new(book(None, two_ends=seen("c"))), book(None, two_ends=seen("c")), 1).save
    assert TWO_ID in held_up.story.opened - held_up.story.ended
    save = replace(held_up, story=replace(held_up.story, seen={**held_up.story.seen, "c": held_up.story.since["start"]}))
    back = look(save, book(ONE_ID, two_ends=seen("c")), 1).save
    assert TWO_ID in back.story.opened and TWO_ID in back.story.ended


WORDS = {name: "the " + name.partition(":")[2] for name in
         ("heading:edge_title", "state:edge_1", "state:edge_2", "button:edge_button", "state:edge_goal")}


def shown(edge: StretchId | None, asks: bool = False, two_ends: Condition | None = None) -> Catalogue:
    """With a goal line of the first stretch, and the page's own words for the end screen. `asks`: that line is about a question."""
    made = book(edge, two_ends)
    goal = line("goal", Slot.GOAL, when=Not(Atom(Fact.OPEN, "o_ash")) if asks else ALWAYS)
    words = tuple(Screen("ui-words", name, ALWAYS, {"text": text}) for name, text in WORDS.items())
    return replace(made, lines={**made.lines, Slot.GOAL: (goal,)}, screens=(*words, Screen("pages", "town", ALWAYS, {"name": "the town"})),
                   people={PersonId(p): (Case(ALWAYS, True),) for p in ("player", "ann", "bob")})


def gone_on(save: Save, edge: StretchId) -> Save:
    """The player presses the end screen's button."""
    return looked(save, catalogue(), save.economy.time, Look(ends=frozenset({edge})), frozenset())


def test_en159_the_end_screen_is_there_a_month_past_the_edge_and_not_with_the_edge_moved_on() -> None:
    made = shown(ONE_ID)
    month = look(look(new(made), made, 1).save, made, 30).save
    got = view(month, made)
    assert got.end is not None
    assert ([x.text for x in got.end.lines], got.end.title, got.end.button, got.end.edge) == (
        ["the edge_1", "the edge_2"], "the edge_title", "the edge_button", ONE_ID)
    assert got.goal == "the edge_goal"
    moved = view(month, shown(TWO_ID))
    assert (moved.end, moved.goal) == (None, "goal")


def test_en159_the_end_screen_waits_for_the_open_stretchs_own_ends() -> None:
    """The third's `opens` holds as soon as the second has told its scene, which goes on telling."""
    made = shown(TWO_ID, two_ends=seen("never"))
    save = new(made)
    for _ in range(4):
        save = look(save, made, 1).save
    assert "b" in save.story.seen
    assert (view(save, made).end, view(save, made).goal) == (None, "goal")


def test_en159_the_end_screen_comes_after_the_visits_scenes() -> None:
    made = shown(ONE_ID)
    unread = look(new(made), made, 1, read=False).save
    assert unread.story.unshown and ONE_ID in unread.story.ended
    assert view(unread, made).end is None
    assert view(replace(unread, story=replace(unread.story, unshown=())), made).end is not None


def test_en159_the_end_screen_comes_once_for_each_place_the_edge_has_stood() -> None:
    at_one = shown(ONE_ID)
    save = gone_on(look(new(at_one), at_one, 1).save, ONE_ID)
    save = decode(encode(look(save, at_one, 3).save))
    assert view(save, at_one).end is None
    assert view(save, at_one).goal == "the edge_goal"
    at_two = shown(TWO_ID)
    for _ in range(4):
        save = look(save, at_two, 1).save
    again = view(save, at_two).end
    assert again is not None and again.edge == TWO_ID
    assert view(gone_on(save, TWO_ID), at_two).end is None


def test_en159_a_save_that_opened_a_later_stretch_is_not_past_an_edge_moved_back() -> None:
    at_two, at_one = shown(TWO_ID, two_ends=seen("never")), shown(ONE_ID)
    save = look(look(new(at_two), at_two, 1).save, at_two, 1).save
    assert {ONE_ID, TWO_ID} <= save.story.opened and ONE_ID in save.story.ended
    assert (view(save, at_one).end, view(save, at_one).goal) == (None, "goal")


def test_en159_a_goal_line_about_a_question_stays() -> None:
    made = shown(ONE_ID, asks=True)
    assert view(look(new(made), made, 1).save, made).goal == "goal"


def test_en159_a_save_from_before_the_end_screen_loads() -> None:
    made = shown(ONE_ID)
    doc = json.loads(encode(look(new(made), made, 1).save))
    del doc["page"]["looked"]["ends"]
    assert view(decode(json.dumps(doc)), made).end is not None


def test_en159_the_sheets_have_the_end_screens_words_and_the_setting_names_a_stretch_of_theirs(made: Catalogue) -> None:
    assert set(WORDS) <= {s.id for s in made.screens if s.kind == "ui-words"}
    assert catalogue_file.EDGE is None or catalogue_file.EDGE in {s.id for s in made.stretches}
    ids = [s.id for s in made.stretches]
    assert replace(made, edge=StretchId("i-4")).beyond == set(ids[ids.index(StretchId("i-4")) + 1:]) != set()
