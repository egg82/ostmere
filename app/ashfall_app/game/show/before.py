"""The save as it was before the scenes nobody has read yet (SC7), as far as a save tells."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...economy.state import Economy
from ...economy.stores import cap
from ...engine.core.segments import Segment
from ...story.questions import held_back
from ...story.reading import Working
from ...story.state import Said, Scene, Story
from ..known import Seam
from ..save import Save
from ..joint import facts_of, working


def unread(save: Save) -> bool:
    return any(scene.lines for scene in save.story.unshown)


def kept_back(save: Save, said: Said) -> bool:
    """A journal line or a note as new as a scene nobody has read may have come with it, and that scene can be from a day before today."""
    return any(line.dawn <= said.dawn for scene in save.story.unread for line in scene.lines)


def before(save: Save, catalogue: Catalogue, seam: Seam, scenes: tuple[Scene, ...] | None = None) -> tuple[Save, Working]:
    """`scenes` are those to undo, the last of the unread ones: with none given, all of them."""
    scenes = save.story.unread if scenes is None else scenes
    if not scenes:
        return save, working(save, catalogue, seam)
    story = _story(save.story, scenes)
    was = replace(save, story=story, economy=_economy(save, catalogue, seam, scenes))
    now, then = facts_of(save, catalogue, seam), working(was, catalogue, seam)
    opened = {s.id for s in catalogue.stretches if s.id in story.opened and now.holds(s.opens) and not then.facts.holds(s.opens)}
    if opened:
        was = replace(was, story=replace(story, opened=story.opened - opened))
        then = working(was, catalogue, seam)
    return was, then


def _story(story: Story, scenes: tuple[Scene, ...]) -> Story:
    """Latest first, so a state that several set ends as it was before the earliest."""
    states, seen = dict(story.states), dict(story.seen)
    for scene in reversed(scenes):
        states.update(scene.was)
        for name in scene.unset:
            states.pop(name, None)
        if scene.first:
            seen.pop(scene.beat, None)
    asked = {q: on for q, on in story.asked.items() if not held_back(story, q)}
    return replace(story, states=states, seen=seen, asked=asked)


def _economy(save: Save, catalogue: Catalogue, seam: Seam, scenes: tuple[Scene, ...]) -> Economy:
    """Less what the scenes gave, but for what went into the builds' piles. A store that has filled again since a scene took from it
    was no fuller than its cap."""
    stores = dict(save.economy.stores)
    for scene in scenes:
        for store, by in scene.moved.items():
            if store in stores:
                kept = stores[store].start_value - (by - scene.piled.get(store, 0))
                stores[store] = Segment(save.economy.time, max(0, kept), 0)
    if over := [s for s, there in stores.items() if there.start_value > save.economy.stores[s].start_value]:
        town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
        for store in over:
            most = max(cap(town, store), save.economy.stores[store].start_value)
            stores[store] = replace(stores[store], start_value=min(stores[store].start_value, most))
    return replace(save.economy, stores=stores)
