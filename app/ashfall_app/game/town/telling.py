"""The order in which what a visit has to say is told: as it happened. At one instant a job's words come before a scene."""
from collections.abc import Iterable
from dataclasses import replace
from math import inf

from ...design.catalogue import Catalogue
from ...design.ids import BeatId
from ...design.records import OnStage
from ...story.state import Result, Said, Scene
from ..page import Ended, Page, stands


def when(page: Page, beat: BeatId) -> float:
    """A scene the page has no time of comes after all that has one."""
    return page.happened.get(beat, inf)


def in_order(page: Page, scenes: Iterable[Scene]) -> tuple[Scene, ...]:
    """Those of one instant stay as they are given."""
    return tuple(sorted(scenes, key=lambda s: when(page, s.beat)))


def next_scene(page: Page, unshown: Iterable[Scene]) -> Scene | None:
    return next((s for s in in_order(page, unshown) if s.lines), None)


def told_later(page: Page, unread: tuple[Scene, ...], scene: Scene) -> tuple[Scene, ...]:
    """Those told after `scene`, in the order they were played, which is the one to undo them by."""
    order = in_order(page, unread)
    after = order[order.index(scene) + 1:]
    return tuple(s for s in unread if s in after)


def waits(page: Page, ended: Ended, unread: Iterable[Scene]) -> bool:
    """A scene nobody has read happened before this job ended, or is the one these words of it come after."""
    after = ended.result.after if isinstance(ended.result, Result) else None
    return any(after == s.beat or ended.at > when(page, s.beat) for s in unread)


def timed(page: Page, unread: tuple[Scene, ...], catalogue: Catalogue, now: int) -> Page:
    """With when each unread scene happened: as it landed (game/going.py), as the stage that brought it was done, or else `now`."""
    return replace(page, happened={s.beat: page.happened.get(s.beat, _brought(page, catalogue, s.beat, now)) for s in unread})


def _brought(page: Page, catalogue: Catalogue, name: BeatId, now: int) -> int:
    beat = catalogue.beats.get(name)
    lands = beat.lands if beat is not None else None
    if not isinstance(lands, OnStage):
        return now
    done = [f.at for e in page.last.ended if isinstance(e.result, Result) and (f := e.result.finish).card == lands.card and f.stage == lands.stage]
    return max(done, default=now)


def read(page: Page, scene: Scene, unread: tuple[Scene, ...]) -> Page:
    """A scene's last line has been on screen. What cards said before it is replaced; what happened after it, and so is told later, is not.
    `unread` are the scenes still to be read."""
    line: Said | None = next((s for s in reversed(scene.lines) if s.text), None)
    at = when(page, scene.beat)
    kept = replace(page, happened={beat: t for beat, t in page.happened.items() if beat != scene.beat})
    if line is None:
        return kept
    ended = tuple(_since(e, scene.beat, at) if not waits(page, e, unread) else e for e in page.last.ended)
    later = any(not e.replaced and not waits(page, e, unread) and any(s.text for s in e.result.lines) for e in ended)
    said = stands(kept, (scene.lines,), {s.line for s in scene.lines})
    return replace(said, last=replace(page.last, ended=ended), top_line=None if later else line)


def _since(ended: Ended, scene: BeatId, at: float) -> Ended:
    """As `scene`, which happened `at` then, has been read. The words that come after it have waited for no more than that."""
    if isinstance(ended.result, Result) and ended.result.after == scene:
        return replace(ended, replaced=False, result=replace(ended.result, after=None))
    return replace(ended, replaced=ended.at <= at)
