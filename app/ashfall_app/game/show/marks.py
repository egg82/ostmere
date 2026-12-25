"""A journal page's marks (design 84): a line's `mark`, drawn by the roll of the town, the day and the kind, and on a page
whose first line brings none, sometimes the charcoal's own. Nothing is kept: the same save draws the same."""
from fractions import Fraction
from hashlib import sha256

from ...design.ids import BeatId
from ...design.records import Slot
from ..told import PageMark
from .before import kept_back
from .desk import Desk

RATES = {PageMark.BLOOD: Fraction(1), PageMark.SOOT: Fraction(9, 10), PageMark.WATER: Fraction(9, 10), PageMark.MUD: Fraction(9, 10),
         PageMark.SMUDGE: Fraction(3, 10), PageMark.INK: Fraction(3, 10)}
PAGE_MARKS = 2
INK_AFTER = BeatId("reading_on")
"""A page of a day after the one it was seen on has ink where an earlier one has a smudge."""


def page_marks(d: Desk, dawn: int) -> tuple[PageMark, ...]:
    """The first line alone says whether the page is one with no mark, so that a day that gets another line loses none."""
    day = [said for said in d.real.story.journal if said.dawn == dawn]
    authored = {x.id: PageMark(x.mark.value) for x in d.catalogue.lines.get(Slot.JOURNAL, ()) if x.mark}

    def drawn(mark: PageMark) -> bool:
        number = int.from_bytes(sha256(f"{d.real.seed}:{dawn}:{mark.value}:mark".encode()).digest()[:8])
        return Fraction(number, 2 ** 64) < RATES[mark]

    own = dict.fromkeys(mark for said in day if not kept_back(d.real, said) and (mark := authored.get(said.line)) and drawn(mark))
    first = authored.get(day[0].line)
    if first is None or not drawn(first):
        seen = d.real.story.seen.get(INK_AFTER)
        plain = PageMark.SMUDGE if seen is None or dawn <= seen.dawn else PageMark.INK
        if drawn(plain):
            return (plain, *own)[:PAGE_MARKS]
    return tuple(own)[:PAGE_MARKS]
