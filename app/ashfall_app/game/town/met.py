"""Whom the player has met (SC52): nobody else is named to them anywhere."""
from collections.abc import Iterator, Mapping, Set
from dataclasses import replace
from math import inf

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import LineKey
from ...story.state import Said, Story
from ..drawn import Picture
from ..page import Page
from .telling import next_scene, waits

_SAID_BY = Same[Mapping[LineKey, PersonId]](keeps=2)
"""By a catalogue: who says each line that has words."""


def met(story: Story, page: Page, was: Story, catalogue: Catalogue, town: Picture | None, on_screen: bool = True) -> frozenset[PersonId]:
    """By one of four ways (rulings 521 and 549): a scene they are in has been read, a line of theirs has been said, a question of theirs
    has been opened, or the town's picture draws them now or has been on screen drawing them. `was` is `story` before the scenes nobody has read, and `town` the picture then.
    Whoever a scene only hears or can leave out is met by a line alone.
    `on_screen`: with those who speak in the scene that is on screen and not yet read to its end."""
    scenes = {who for beat in was.seen if (b := catalogue.beats.get(beat)) for who in b.who if who not in (*b.heard, *(p for p, _ in b.leaves_out))}
    asked = {who for offer in page.looked.questions if offer in catalogue.questions for who in catalogue.questions[offer].who}
    drawn = {f.person for f in town.figures} if town else set[PersonId]()
    return frozenset({PLAYER} | scenes | asked | _speakers(catalogue, _heard(story, page, on_screen)) | page.looked.people | drawn)


def in_order(page: Page, met: Set[PersonId], catalogue: Catalogue) -> tuple[PersonId, ...]:
    """The order that is kept, then those of `met` that it doesn't have, in the catalogue's order. In a save with none kept, whoever
    has spoken stands first, by the first day they did."""
    kept = page.met_order
    new = [who for who in catalogue.people if who in met and who not in (kept or ())]
    if kept is None:
        new.sort(key=lambda who: page.spoke.get(who, (inf,))[0])
    return (*(kept or ()), *new)


def _heard(story: Story, page: Page, on_screen: bool) -> Set[LineKey]:
    """What has been said on screen. What comes with a scene nobody has read, or after it, hasn't been yet."""
    last, told = page.last, _told(story, page)
    behind = {s.line for s in (*last.talk, *(s for e in last.ended for s in e.result.lines))} - told
    held = {s.line for scene in story.unread for s in scene.lines} | behind
    return story.said - held | told | ({s.line for s in _playing(story, page)} if on_screen else set[LineKey]())


def _told(story: Story, page: Page) -> set[LineKey]:
    """The last visit's words that no unread scene holds back."""
    last, unread = page.last, story.unread
    ended = (s for e in last.ended if not waits(page, e, unread) for s in e.result.lines)
    return {s.line for s in (*last.coming_home, *(() if unread else last.talk), *ended)}


def remembered(story: Story, page: Page, catalogue: Catalogue) -> Page:
    """`page` before a visit or a scene takes its words off the screen: whoever was met by them stays met (ruling 549). The story doesn't
    keep a coming home, a job's end or a reply as said. A line that the page hasn't said it has shown meets nobody."""
    spoke = _speakers(catalogue, _told(story, page) - page.unheard - page.unseen)
    return replace(page, looked=replace(page.looked, people=page.looked.people | spoke))


def _playing(story: Story, page: Page) -> Iterator[Said]:
    """The scene on screen, which names its speakers itself."""
    scene = next_scene(page, story.unshown)
    yield from scene.lines if scene else ()


def _speakers(catalogue: Catalogue, heard: Set[LineKey]) -> set[PersonId]:
    """A line with no words was never heard, though the story counts it as said (ruling 427)."""
    by = _SAID_BY.of(catalogue, lambda: {x.id: PersonId(x.who) for lines in catalogue.lines.values() for x in lines if x.text and x.who in catalogue.people})
    return {by[line] for line in heard if line in by}
