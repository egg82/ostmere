"""What goes into the record of what happened (SC52): each line once, when it has been on screen, on the day it was told."""
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, fields, replace

from ....design.catalogue import Catalogue
from ....design.ids import BeatId
from ....engine.core.ids import LineKey
from ...known import Seam
from ...save import Save
from ...told import Cause, DaySpoken, Spoken
from .. import said
from ..desk import desk
from ..leads import NOWHERE
from . import causes


@dataclass(frozen=True)
class Kept:
    day: int
    """The day the line is of, which the journal goes by too (Said.dawn)."""
    line: DaySpoken


def _with(line: Spoken, cause: Cause | None) -> DaySpoken:
    return DaySpoken(**{f.name: getattr(line, f.name) for f in fields(Spoken)}, cause=cause)


def heard(save: Save, catalogue: Catalogue, seam: Seam) -> tuple[Save, tuple[Kept, ...]]:
    """The coming home, finished cards' words and talk that have been on screen and aren't in the record, in the order the page
    has them, and the save that knows they are in it. What the page hasn't said it has shown stays in Page.unkept. A scene's
    own lines are read_out's."""
    awaiting = save.page.unheard | save.page.unseen
    unkept = Counter(key for key in save.page.unkept if key not in awaiting)
    if not unkept:
        return save, ()
    d, last = desk(save, catalogue, seam), save.page.last
    there = [x for x in (*said.home(d, NOWHERE), *(x for e in said.ended(d) for x in e.lines), *said.talk(d)) if x.text]
    all_said = (*last.coming_home, *(s for e in last.ended for s in e.result.lines), *last.talk)
    hidden = Counter(s.line for s in all_said if s.text) - Counter(x.line for x in there)
    wanted = unkept - hidden   # what is held back is the newest of its kind
    times = Counter(x.line for x in there)
    days = {key: [s.dawn for s in all_said if s.text and s.line == key][:n] for key, n in times.items()}
    found = list[Kept]()
    for line in reversed(there):
        day = days[line.line].pop()
        if wanted[line.line]:   # the last ones: an earlier one with the same key is in the record
            wanted[line.line] -= 1
            found.append(Kept(day, _with(line, causes.of_line(d, line.line))))
    found.reverse()
    taken = Counter(x.line.line for x in found)
    left = list[LineKey]()
    for key in save.page.unkept:
        if taken[key]:
            taken[key] -= 1
        else:
            left.append(key)
    return dated(replace(save, page=replace(save.page, unkept=tuple(left))), found), tuple(found)


def read_out(save: Save, catalogue: Catalogue, beat: BeatId, seam: Seam) -> tuple[Kept, ...]:
    """The scene's lines, from the save that still has it unread."""
    scene = next((s for s in save.story.unshown if s.beat == beat), None)
    if scene is None:
        return ()
    days = {s.line: s.dawn for s in scene.lines}
    d = desk(save, catalogue, seam)
    cause = causes.of_scene(d, beat)
    return tuple(Kept(days[x.line], _with(x, cause)) for x in said.scene_lines(d, scene) if x.text)


def dated(save: Save, lines: Iterable[Kept]) -> Save:
    """With the days of `lines` among those that have a page, and among those of whoever spoke."""
    lines = tuple(lines)
    days = {*save.page.days, *(x.day for x in lines)}
    spoke = {who: {*on} for who, on in save.page.spoke.items()}
    for x in lines:
        if x.line.person is not None:
            spoke.setdefault(x.line.person, set()).add(x.day)
    return replace(save, page=replace(save.page, days=tuple(sorted(days)), spoke={who: tuple(sorted(on)) for who, on in spoke.items()}))
