"""What goes into the record of what happened (SC52): each line once, as it is told, which is when the view first has it."""
from collections import Counter
from dataclasses import replace

from ....design.catalogue import Catalogue
from ....design.ids import BeatId
from ....engine.core.ids import LineKey
from ...known import Seam
from ...save import Save
from ...told import Spoken
from .. import said
from ..desk import desk


def heard(save: Save, catalogue: Catalogue, seam: Seam) -> tuple[Save, tuple[Spoken, ...]]:
    """The coming home, finished cards' words and talk that the view has and the record doesn't, in the order the page has them,
    and the save that knows they are in it. What the view holds back for an unread scene stays in Page.unkept. A scene's own
    lines are read_out's."""
    unkept = Counter(save.page.unkept)
    if not unkept:
        return save, ()
    d, last = desk(save, catalogue, seam), save.page.last
    there = [x for x in (*said.home(d), *(x for e in said.ended(d) for x in e.lines), *said.talk(d)) if x.text]
    all_said = (*last.coming_home, *(s for e in last.ended for s in e.result.lines), *last.talk)
    hidden = Counter(s.line for s in all_said if s.text) - Counter(x.line for x in there)
    wanted = unkept - hidden   # what is held back is the newest of its kind
    found = list[Spoken]()
    for line in reversed(there):
        if wanted[line.line]:   # the last ones: an earlier one with the same key is in the record
            wanted[line.line] -= 1
            found.append(line)
    found.reverse()
    taken = Counter(x.line for x in found)
    left = list[LineKey]()
    for key in save.page.unkept:
        if taken[key]:
            taken[key] -= 1
        else:
            left.append(key)
    return dated(replace(save, page=replace(save.page, unkept=tuple(left))), tuple(found)), tuple(found)


def read_out(save: Save, catalogue: Catalogue, beat: BeatId, seam: Seam) -> tuple[Spoken, ...]:
    """The scene's lines, from the save that still has it unread."""
    scene = next((s for s in save.story.unshown if s.beat == beat), None)
    return () if scene is None else tuple(x for x in said.scene_lines(desk(save, catalogue, seam), scene) if x.text)


def dated(save: Save, lines: tuple[Spoken, ...]) -> Save:
    """With today among the days that have a page, if `lines` is anything."""
    today = save.calendar.days
    if not lines or today in save.page.days:
        return save
    return replace(save, page=replace(save.page, days=(*save.page.days, today)))
