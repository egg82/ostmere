"""The coming-home scene (EN24 to EN26): an opener, what was finished while the player was away, and what is waiting."""
from dataclasses import replace
from fractions import Fraction

from ..design.conditions import Fact
from ..design.records import Line, Slot
from ..design.scenes.landing import last_stage
from ..engine.core.ids import CardId, LineKey
from .lines import fill, speaks
from .reading import Working
from .state import Said

OPENER, FINISHED, WAITING = Fraction(1), Fraction(2), Fraction(3)
"""The `seq` of each part."""


def coming_home(work: Working, last: int) -> tuple[Said, ...]:
    """All three parts are picked before any is said. Only what finished after `last` is named."""
    built = _built(work, last)
    opener = _part(work, OPENER, but=work.story.last_return)
    parts = (opener, _part(work, FINISHED) if built else None, _part(work, WAITING))
    lines = tuple(line for line in parts if line is not None)
    said = tuple(Said(line.id, fill(line, work.facts, {}, built), work.now.dawn) for line in lines if line.text)
    work.change(replace(work.story, last_return=opener.id if opener is not None and opener.text else None))
    for line in lines:
        work.put(line.sets)
    return said


def _part(work: Working, seq: Fraction, but: LineKey | None = None) -> Line | None:
    """From the latest stretch to have opened of those that wrote this part, the first version that holds, `but` left out."""
    wrote = [line for line in work.catalogue.lines.get(Slot.RETURN, ())
             if line.seq == seq and work.facts.value((Fact.OPENED, line.stretch))]
    return next((line for line in wrote
                 if line.stretch == wrote[0].stretch and line.id != but and speaks(line, work.facts)), None)


def _built(work: Working, last: int) -> tuple[CardId, ...]:
    """Cards finished since, oldest first, that have a name to be told by."""
    done = (f.card for f in work.story.owed if f.at > last and last_stage(work.catalogue.cards[f.card], f.stage))
    return tuple(dict.fromkeys(card for card in done if f"built:{card}" in work.catalogue.lines))
