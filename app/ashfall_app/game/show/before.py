"""The save as it was before the scenes nobody has read yet (SC7), as far as a save tells."""
from dataclasses import replace

from ...design.cards import AddTo, Sets
from ...design.catalogue import Catalogue
from ...design.conditions import Value
from ...design.ids import StateId
from ...economy.state import Economy
from ...engine.core.segments import Segment
from ...story.questions import held_back
from ...story.reading import Working
from ...story.state import Said, Story
from ..known import Seam
from ..save import Save
from ..joint import facts_of, working


def unread(save: Save) -> bool:
    return any(scene.lines for scene in save.story.unshown)


def kept_back(save: Save, said: Said) -> bool:
    """A journal line or a note as new as a scene nobody has read may have come with it, and that scene can be from a day before today."""
    return any(line.dawn <= said.dawn for scene in save.story.unshown for line in scene.lines)


def before(save: Save, catalogue: Catalogue, seam: Seam) -> tuple[Save, Working]:
    """A state that a scene set is as it started, because the save doesn't keep what it was."""
    if not unread(save):
        return save, working(save, catalogue, seam)
    story = _story(save.story, catalogue)
    was = replace(save, story=story, economy=_economy(save))
    now, then = facts_of(save, catalogue, seam), working(was, catalogue, seam)
    opened = {s.id for s in catalogue.stretches if s.id in story.opened and now.holds(s.opens) and not then.facts.holds(s.opens)}
    if opened:
        was = replace(was, story=replace(story, opened=story.opened - opened))
        then = working(was, catalogue, seam)
    return was, then


def _story(story: Story, catalogue: Catalogue) -> Story:
    states, seen, answered = dict(story.states), dict(story.seen), dict(story.answered)
    for scene in story.unshown:
        beat = catalogue.beats.get(scene.beat)
        if beat is None:
            continue
        said = {line.line for line in scene.lines}
        played = [line.sets for line in catalogue.lines.get(str(beat.id), ()) if line.id in said or not line.text]
        for sets in (beat.sets, *played):
            _undo(sets, states)
        if scene.first:
            seen.pop(beat.id, None)
    asked = {q: on for q, on in story.asked.items() if not held_back(story, q)}
    return replace(story, states=states, seen=seen, answered=answered, asked=asked)


def _undo(sets: Sets, states: dict[StateId, Value]) -> None:
    for name, to in sets.items():
        was = states.get(name)
        if isinstance(to, AddTo) and isinstance(was, int):
            states[name] = was - to.by
        else:
            states.pop(name, None)


def _economy(save: Save) -> Economy:
    """Less what the scenes gave, but for what went into the builds' piles."""
    stores = dict(save.economy.stores)
    for scene in save.story.unshown:
        for store, by in scene.moved.items():
            if store in stores:
                kept = stores[store].start_value - (by - scene.piled.get(store, 0))
                stores[store] = Segment(save.economy.time, max(0, kept), 0)
    return replace(save.economy, stores=stores)
