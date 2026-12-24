"""The last stretch the app opens (EN159): one setting, and no stretch after it opens whatever its `opens` says."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact
from ashfall_app.design.ids import StretchId
from ashfall_app.design.records import Stretch
from ashfall_app.game.save import Save
from tests.story.small import ONE_ID, TWO_ID, beat, catalogue, look, new, seen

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
