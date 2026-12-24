"""The playing scene's own picture (SC12): its backdrop as things stand at the moment it tells of, so with what it and those
before it have done and nothing that a later unread scene brings."""
from dataclasses import replace

from ...design.records import Beat
from ...economy.loop import Loop
from ...story.reading import Working
from ...story.state import Scene
from ..drawn import Light, Picture
from ..town import drawn, story_light
from ..town.now import now_of
from .before import before
from .desk import Desk


def backdrop(d: Desk, scene: Scene) -> Picture | None:
    """None: the sheets have no picture for its backdrop. Its words are those from before any unread scene, so that the picture
    gives no name ahead of the line that gives it."""
    beat = d.catalogue.beats[scene.beat]
    unread = d.real.story.unread
    was, work = before(d.real, d.catalogue, d.seam, unread[unread.index(scene) + 1:])
    now = now_of(d.catalogue, was.story, Loop(was.economy, d.catalogue, work.facts).now())
    return drawn(d.catalogue, work.facts, beat.backdrop, _light(d, beat, work), replace(now, scene=beat.who, asked=(), built=()),
                 told=d.facts)


def _light(d: Desk, beat: Beat, work: Working) -> Light:
    """The beat's own, but a day in a stretch that keeps the town dark or cold is that (ruling 561)."""
    light = Light(beat.light)
    town = next((story_light(s, work.facts) for s in d.catalogue.stretches if s.id == beat.stretch), None)
    return town if light is Light.DAY and town in (Light.DARK, Light.COLD) else light
