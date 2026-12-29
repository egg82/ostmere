"""The level a visit keeps as the second stretch opens (EN84)."""
from dataclasses import dataclass, replace

from ashfall_app.design.ids import StretchId
from ashfall_app.economy.arcana import COUNTS_FROM, gained
from ashfall_app.game.joint import settled
from tests.story.small import TWO_ID, World, beat, catalogue, look, new, seen


@dataclass
class Town(World):
    level: int = 0

    def arcana(self) -> int:
        return self.level


def test_en84_the_level_is_kept_as_the_stretch_opens_and_never_again() -> None:
    book = catalogue((beat("a"),), second_opens=seen("a"))
    book = replace(book, stretches=tuple(replace(s, id=COUNTS_FROM) if s.id == TWO_ID else s for s in book.stretches))
    before = new(book)
    assert (before.economy.arcana_from, StretchId("iv-1") in before.story.opened) == (None, False)
    opened = settled(look(before, book, 1, Town(level=4)).save, book, Town(level=4).seam())   # as the next request loads it
    later = look(opened, book, 1, Town(level=6)).save
    assert (opened.economy.arcana_from, later.economy.arcana_from, gained(later.economy, 6)) == (4, 4, 2)
    old = replace(later, economy=replace(later.economy, arcana_from=None))
    assert look(old, book, 0, Town(level=6)).save.economy.arcana_from == 6
