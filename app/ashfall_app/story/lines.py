"""Which version of a line plays (EN71), and a line as the player sees it (EN73)."""
import re
from collections.abc import Callable, Mapping
from fractions import Fraction
from functools import partial
from itertools import groupby
from typing import Protocol

from ..design.catalogue import Catalogue
from ..design.conditions import Condition, Facts, Value
from ..design.evaluate import first
from ..design.facts import KeptFacts
from ..design.ids import BUILT, BeatId
from ..design.records import Blank, Line, Slot
from ..design.saying.sums import Answer, NoNumber, comes_to
from ..design.saying.words import digits, said, words
from ..design.sum_language import Ref
from ..engine.core.ids import CardId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .reading import Working

CARD, TELLING = "card:", "telling"
"""What a card's own lines play in, and the game's own voice."""
FIGURED = (Slot.GOAL, Slot.SCREEN)
"""With cards and their buttons, where a plain number that voice says is in digits. Everywhere else it is in words (EN74)."""


class Holds(Protocol):
    def holds(self, when: Condition) -> bool: ...


def speaks(line: Line, facts: Holds) -> bool:
    """Its `when` holds, and nothing hushes it (EN12)."""
    return facts.holds(line.hush) and facts.holds(line.when)


def versions(catalogue: Catalogue, where: Slot | str, facts: Facts) -> tuple[Line, ...]:
    """For each `seq`, the first version that holds."""
    by_seq = groupby(catalogue.lines.get(where, ()), key=lambda line: line.seq)
    held = (next((line for line in group if speaks(line, facts)), None) for _, group in by_seq)
    return tuple(line for line in held if line is not None)


BLANK = re.compile(r"\{([^{}]*)\}")
UNKNOWN = "[?]"
"""What a player sees where a run has no number for a blank: a mark, never a made-up number (EN73)."""


def fill(work: Working, line: Line, moved: Mapping[StoreId, int] | None = None, built: tuple[CardId, ...] = ()) -> str:
    """The line as somebody says it now. `moved` is what its scene's gives and takes come to, in engine units, and `built` what
    coming home names."""
    if not line.blanks:
        return line.text

    def put(found: re.Match[str]) -> str:
        if (blank := line.blanks.get(found[1])) is None:
            return found[0]
        around = found.string[:found.start()], found.string[found.end():]
        return _said(work, line, blank, moved or {}, built, around)
    return " ".join(BLANK.sub(put, line.text).split())


def _said(work: Working, line: Line, blank: Blank, moved: Mapping[StoreId, int], built: tuple[CardId, ...],
          around: tuple[str, str]) -> str:
    try:
        return worth(work, line, blank, moved, built, around)
    except NoNumber:
        return UNKNOWN


def worth(work: Working, line: Line, blank: Blank, moved: Mapping[StoreId, int], built: tuple[CardId, ...],
          around: tuple[str, str]) -> str:
    """Raises NoNumber."""
    which = first(blank.sum, work.facts.holds)
    if which is None:
        raise NoNumber(f"{line.id}: none of its cases holds")
    if which == BUILT:
        return " ".join(fill(work, told) for card in built for told in versions(work.catalogue, f"built:{card}", work.facts) if told.text)

    def numbers(facts: KeptFacts) -> Callable[[Ref], Answer]:
        rest = work.numbers(facts)
        return lambda ref: _moves(work, line, ref, moved) if ref.kind in ("gives", "takes") else rest(ref)
    shown = line.where in FIGURED or str(line.where).startswith(CARD)
    plain = digits if shown and line.who == TELLING else words
    answer = comes_to(work.catalogue.sums[which].body, work.facts, numbers, partial(_word, work.catalogue))
    return said(answer, blank.style, plain, *around)


def _moves(work: Working, line: Line, ref: Ref, moved: Mapping[StoreId, int]) -> Answer:
    """In that scene's own lines what it really moved, and anywhere else what the scene says it moves."""
    beat, item = work.catalogue.beats[BeatId(ref.parts[0])], StoreId(ref.parts[1])
    if line.where in (beat.id, beat.says):
        return Fraction(abs(moved.get(item, 0)), QUANTITY_SCALE)
    found = [m for m in beat.moves if m.store == item and m.takes == (ref.kind == "takes")]
    if not found or found[0].part or found[0].each is not None:
        raise NoNumber(ref.text)
    return found[0].amount


def _word(catalogue: Catalogue, state: str, value: Value) -> str:
    """What ui-words calls it, its own row before the one for every state."""
    name = str(value).lower() if isinstance(value, bool) else str(value)
    rows = {s.id: s for s in catalogue.screens if s.kind == "ui-words"}
    for row in (f"value:{state}={name}", f"value:{state.rpartition('_')[0]}={name}", f"value:*={name}", f"skill:{name}"):
        if row in rows:
            return str(rows[row].fields["text"])
    raise NoNumber(f"no word for {state}={name}")
