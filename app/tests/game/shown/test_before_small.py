"""What a state was before the scenes nobody has read yet (SC7), with the scenes played by a visit."""
from dataclasses import replace

from ashfall_app.design.cards import AddTo, SetTo
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import StateKind
from ashfall_app.game.known import Seam
from ashfall_app.game.show.before import before
from tests.story import small

MOOD, COUNT, MET = StateId("mood"), StateId("count"), StateId("met")


def test_two_unread_scenes_that_set_one_state_give_back_what_it_was_before_the_first():
    first = replace(small.beat("B1"), sets={MOOD: SetTo("low"), COUNT: AddTo(2), MET: SetTo(True)})
    second = replace(small.beat("B2"), sets={MOOD: SetTo("high"), COUNT: AddTo(1), MET: SetTo(False)})
    mood = replace(small.state("mood", StateKind.CHOICE), values=("plain", "calm", "low", "high"), start="plain")
    made = small.catalogue(beats=(first, second), states=(mood, small.state("count", StateKind.COUNT), small.state("met")))
    got = small.look(small.with_states(small.new(made), mood="calm", count=3), made, read=False)
    assert small.names(got) == ["B1", "B2"] and got.save.story.states == {MOOD: "high", COUNT: 6, MET: False}
    was, _ = before(got.save, made, Seam())
    assert was.story.states == {MOOD: "calm", COUNT: 3}


def test_a_state_that_only_a_line_nobody_was_given_would_set_stays_as_it_is():
    """A line with no text is never said, so whether its `sets` were applied isn't in what was said."""
    quiet = replace(small.line("quiet", "B1", 2, small.flag("never"), sets={MOOD: SetTo(False)}), text="")
    loud = replace(small.line("done", "B1", 3, sets={COUNT: SetTo(True)}), text="")
    made = small.catalogue(beats=(small.beat("B1"),), lines=(small.line("said", "B1"), quiet, loud),
                           states=(small.state("mood"), small.state("count"), small.state("never")))
    got = small.look(small.with_states(small.new(made), mood=True), made, read=False)
    assert got.save.story.states == {MOOD: True, COUNT: True}
    was, _ = before(small.with_states(got.save, mood=False), made, Seam())
    assert was.story.states == {MOOD: False}, "set since the scene, by something else"


def test_what_a_scene_keeps_of_the_states_it_set_is_written_in_one_order():
    """A set of names is gone over in another order by another process, and the same save has to be written the same way."""
    names = tuple(f"s{n:02}" for n in range(12))
    sets = {StateId(name): SetTo(True) for name in names}
    made = small.catalogue(beats=(replace(small.beat("B1"), sets=sets),), lines=(small.line("said", "B1"),),
                           states=tuple(small.state(name) for name in names))
    got = small.look(small.with_states(small.new(made), **dict.fromkeys(names, False)), made, read=False)
    [scene] = got.save.story.unshown
    assert list(scene.was) == sorted(sets)
