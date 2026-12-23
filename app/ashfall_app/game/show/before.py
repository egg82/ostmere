"""The save as it was before the scenes nobody has read yet (SC7), as far as a save tells."""
from dataclasses import replace

from ...design.catalogue import Catalogue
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
    if not unread(save):
        return save, working(save, catalogue, seam)
    story = _story(save.story)
    was = replace(save, story=story, economy=_economy(save))
    now, then = facts_of(save, catalogue, seam), working(was, catalogue, seam)
    opened = {s.id for s in catalogue.stretches if s.id in story.opened and now.holds(s.opens) and not then.facts.holds(s.opens)}
    if opened:
        was = replace(was, story=replace(story, opened=story.opened - opened))
        then = working(was, catalogue, seam)
    return was, then


def _story(story: Story) -> Story:
    """Latest first, so a state that several set ends as it was before the earliest."""
    states, seen = dict(story.states), dict(story.seen)
    for scene in reversed(story.unshown):
        states.update(scene.was)
        for name in scene.unset:
            states.pop(name, None)
        if scene.first:
            seen.pop(scene.beat, None)
    asked = {q: on for q, on in story.asked.items() if not held_back(story, q)}
    return replace(story, states=states, seen=seen, asked=asked)


def _economy(save: Save) -> Economy:
    """Less what the scenes gave, but for what went into the builds' piles."""
    stores = dict(save.economy.stores)
    for scene in save.story.unshown:
        for store, by in scene.moved.items():
            if store in stores:
                kept = stores[store].start_value - (by - scene.piled.get(store, 0))
                stores[store] = Segment(save.economy.time, max(0, kept), 0)
    return replace(save.economy, stores=stores)
