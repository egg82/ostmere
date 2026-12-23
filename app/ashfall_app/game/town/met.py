"""Whom the player has met (SC52): nobody else is named to them anywhere."""
from collections.abc import Iterator, Set

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import LineKey
from ...story.state import Said, Story
from ..drawn import Picture
from ..page import Page


def met(story: Story, page: Page, was: Story, catalogue: Catalogue, town: Picture | None) -> frozenset[PersonId]:
    """By one of three ways (ruling 521): a scene they are in has been read, a line of theirs has been said, or the town's picture draws
    them now or has been on screen drawing them. `was` is `story` before the scenes nobody has read, and `town` the picture then."""
    scenes = {who for beat in was.seen if beat in catalogue.beats for who in catalogue.beats[beat].who}
    drawn = {f.person for f in town.figures} if town else set[PersonId]()
    return frozenset({PLAYER} | scenes | _speakers(catalogue, _heard(story, page)) | page.looked.people | drawn)


def _heard(story: Story, page: Page) -> Set[LineKey]:
    """What has been said on screen. What comes with a scene nobody has read, or after it, hasn't been yet."""
    last, waiting = page.last, story.unread
    unread = {scene.beat for scene in waiting}
    ended = [(e.result.after in unread, s) for e in last.ended for s in e.result.lines]
    held = {s.line for scene in waiting for s in scene.lines} | {s.line for late, s in ended if late} | {s.line for s in last.talk if waiting}
    told = (*last.coming_home, *(s for s in last.talk if not waiting), *(s for late, s in ended if not late), *_playing(story))
    return story.said - held | {s.line for s in told}


def _playing(story: Story) -> Iterator[Said]:
    """The scene on screen, which names its speakers itself."""
    yield from next((scene.lines for scene in story.unshown if scene.lines), ())


def _speakers(catalogue: Catalogue, heard: Set[LineKey]) -> set[PersonId]:
    """A line with no words was never heard, though the story counts it as said (ruling 427)."""
    return {PersonId(x.who) for lines in catalogue.lines.values() for x in lines if x.id in heard and x.text and x.who in catalogue.people}
