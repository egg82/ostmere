"""The coming-home scene (EN24 to EN26): an opener, what was finished while the player was away, and what is waiting."""
from dataclasses import replace

from ..design.conditions import Fact
from ..design.records import HOME_SEQ, HomePart, Line, Slot
from ..design.saying.versions import speaks, versions
from ..design.scenes.landing import last_stage
from ..engine.core.ids import CardId, LineKey
from .lines import fill
from .reading import Working
from .results import said
from .state import Said


def coming_home(work: Working, last: int) -> tuple[Said, ...]:
    """All three parts are picked before any is said. Only what finished after `last` is named. A line left with no words isn't
    shown (ruling 352)."""
    built = _built(work, last)
    opener = _part(work, HomePart.OPENER, but=work.story.last_return)
    parts = (opener, _part(work, HomePart.FINISHED), _part(work, HomePart.WAITING))
    lines = tuple(line for line in parts if line is not None)
    spoken = tuple(said(work, line, words) for line in lines if (words := fill(work, line, built=built)))
    work.change(replace(work.story, last_return=opener.id if opener is not None and opener.text else None))
    for line in lines:
        work.put(line.sets)
    return spoken


def _part(work: Working, part: HomePart, but: LineKey | None = None) -> Line | None:
    """From the latest stretch to have opened of those that wrote this part, the first version that holds, `but` left out."""
    wrote = [line for line in work.catalogue.lines.get(Slot.RETURN, ())
             if line.seq == HOME_SEQ[part] and work.facts.value((Fact.OPENED, line.stretch))]
    return next((line for line in wrote
                 if line.stretch == wrote[0].stretch and line.id != but and speaks(line, work.facts)), None)


def _built(work: Working, last: int) -> tuple[CardId, ...]:
    """Cards finished since, oldest first, that have words to be told in."""
    done = (f.card for f in work.story.owed if f.at > last and last_stage(work.catalogue.cards[f.card], f.stage))
    return tuple(dict.fromkeys(card for card in done if any(line.text for line in versions(work.catalogue, f"built:{card}", work.facts))))
