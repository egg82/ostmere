"""Which version of a line plays (EN71), and a line as the player sees it (EN73)."""
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from functools import partial
from itertools import groupby
from math import ceil, floor
from typing import Protocol

from ..design.catalogue import Catalogue
from ..design.conditions import Condition, Fact, Facts, Value
from ..design.evaluate import first
from ..design.facts import KeptFacts
from ..design.ids import BUILT, PLAYER, BeatId, PersonId, StateId
from ..design.records import Blank, Line, Screen, Slot
from ..design.saying.sums import Answer, NeverOut, NoNumber, comes_to
from ..design.saying.words import digits, nearest, said, words
from ..design.sets import applied
from ..design.sum_language import Node, Ref, nodes
from ..design.until_change.same import Same
from ..engine.core.ids import CardId, OfferId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .reading import Working

CARD, TELLING = "card:", "telling"
"""What a card's own lines play in, and the game's own voice."""
FIGURED = (Slot.GOAL, Slot.SCREEN)
"""With cards and their buttons, where a plain number that voice says is in digits. Everywhere else it is in words (EN74)."""
BY_ANSWER = frozenset({"game:last_lamp_reach"})
"""Names that differ from one of a card's answers to the next, so that an answer's own words ask them as though it were given."""
BY_CARD = frozenset({"game:job_days_left", "game:share_days_left"})
"""Names that are the number of the job whose card the line is on."""
BY_SHARE = frozenset({"game:nights_out_share"})
"""Names that have no number while no share is set, so that an answer's line that says one is left out, as a card's is (1263)."""


class Holds(Protocol):
    def holds(self, when: Condition) -> bool: ...


def speaks(line: Line, facts: Holds) -> bool:
    """Its `when` holds, and nothing hushes it (EN12)."""
    return facts.holds(line.hush) and facts.holds(line.when)


def _any(line: Line) -> bool:
    return True


_HELD = Same[dict[Slot | str, tuple[Line, ...]]]()


def versions(catalogue: Catalogue, where: Slot | str, facts: Facts, fits: Callable[[Line], bool] = _any) -> tuple[Line, ...]:
    """For each `seq`, the first version that holds, of those that `fits` lets in."""
    if fits is _any and isinstance(facts, KeptFacts):
        known = _HELD.of(facts.stands, dict[Slot | str, tuple[Line, ...]])
        if where not in known:
            known[where] = _versions(catalogue, where, facts, fits)
        return known[where]
    return _versions(catalogue, where, facts, fits)


def _versions(catalogue: Catalogue, where: Slot | str, facts: Facts, fits: Callable[[Line], bool]) -> tuple[Line, ...]:
    by_seq = groupby(filter(fits, catalogue.lines.get(where, ())), key=lambda line: line.seq)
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
        return _said(work, line, blank, moved or {}, built, found.string[:found.start()])
    return " ".join(BLANK.sub(put, line.text).split())


def _said(work: Working, line: Line, blank: Blank, moved: Mapping[StoreId, int], built: tuple[CardId, ...],
          before: str) -> str:
    try:
        return worth(work, line, blank, moved, built, before)
    except NoNumber:
        return UNKNOWN


def worth(work: Working, line: Line, blank: Blank, moved: Mapping[StoreId, int], built: tuple[CardId, ...],
          before: str) -> str:
    """`before` is the line up to the blank. Raises NoNumber, also where daily talk would count nothing and has no `zero` words (ruling 615)."""
    shown = line.where in FIGURED or str(line.where).startswith(CARD)
    plain = digits if shown and line.who == TELLING else words
    if blank.people:
        there = sum(work.facts.holds(when) and work.facts.busy(person) is None for person, when in blank.people)
        return said(_counted(line, blank, Fraction(there)), blank.style, plain, before, blank.zero)
    which = first(blank.sum, work.facts.holds)
    if which is None:
        raise NoNumber(f"{line.id}: none of its cases holds")
    if which == BUILT:
        return " ".join(fill(work, told) for card in built for told in versions(work.catalogue, f"built:{card}", work.facts) if told.text)

    def numbers(facts: KeptFacts) -> Callable[[Ref], Answer]:
        rest = work.numbers(facts)

        def ask(ref: Ref) -> Answer:
            if ref.kind in ("gives", "takes"):
                return _moves(work, line, ref, moved)
            if ref.text in BY_CARD:
                return rest(_of_card(work, line, ref))
            return work.numbers(_as_answered(work.catalogue, line, facts))(ref) if ref.text in BY_ANSWER else rest(ref)
        return ask
    body = work.catalogue.sums[which].body
    try:
        answer = comes_to(body, work.facts, numbers, partial(word, work.catalogue, work.facts))
    except NeverOut:
        if not blank.never:
            raise
        return said(blank.never, "", plain, before)
    if isinstance(answer, Fraction) and (isinstance(body, Ref) or not blank.style):   # Only as it is said: a sum that reckons with a store has what is there.
        answer = _whole(work.catalogue, body, answer, bool(blank.style))
    return said(_counted(line, blank, answer), blank.style, plain, before, blank.zero)


def _of_card(work: Working, line: Line, ref: Ref) -> Ref:
    card = str(line.where).removeprefix(CARD)
    if CardId(card) not in work.catalogue.cards:
        raise NoNumber(f"{line.id} is on no job")
    return replace(ref, kind="share_days", parts=(card,))


def _whole(catalogue: Catalogue, body: Node, answer: Fraction, styled: bool) -> Fraction:
    """A count of things in whole ones: of a store as the page counts it, of anything else the game counts the nearest. A figure of the
    sheets is said as it is written, and one with an `as` of its own by that, but for a store that the page rounds up."""
    counted = [ref for ref in nodes(body) if isinstance(ref, Ref) and ref.kind in ("store", "game")]
    stores = {StoreId(ref.parts[0]) for ref in counted if ref.kind == "store"}
    if not counted or styled and not stores & catalogue.rounded_up:
        return answer
    return Fraction(ceil(answer) if stores & catalogue.rounded_up else floor(answer) if stores else nearest(answer))


def _as_answered(catalogue: Catalogue, line: Line, facts: KeptFacts) -> KeptFacts:
    """With the states its answer sets, where the line is one of an answer's own words in any version."""
    question = catalogue.questions.get(OfferId(str(line.where).removeprefix(CARD)))
    words = {other.id for other in catalogue.lines.get(line.where, ()) if other.seq == line.seq}
    given = next((a for a in (question.answers if question else ()) if words.intersection(a.card)), None)
    if given is None:
        return facts

    def now(name: StateId) -> Value:
        value = facts.value((Fact.STATE, name))
        assert not isinstance(value, frozenset)
        return value
    return facts.supposing({(Fact.STATE, str(name)): value for name, value in applied(given.sets, now).items()})


def _counted(line: Line, blank: Blank, answer: Answer) -> Answer:
    if answer == 0 and not blank.zero and line.where in (Slot.CHATTER, Slot.NAG):
        raise NoNumber(f"{line.id}: there is nothing to count")
    return answer


def _moves(work: Working, line: Line, ref: Ref, moved: Mapping[StoreId, int]) -> Answer:
    """In that scene's own lines what it really moved, and anywhere else what the scene says it moves."""
    beat, item = work.catalogue.beats[BeatId(ref.parts[0])], StoreId(ref.parts[1])
    if line.where in (beat.id, beat.says):
        return Fraction(abs(moved.get(item, 0)), QUANTITY_SCALE)
    found = [m for m in beat.moves if m.store == item and m.takes == (ref.kind == "takes")]
    if not found or found[0].part or found[0].each is not None:
        raise NoNumber(ref.text)
    return found[0].amount


def called(rows: Sequence[Screen], person: str, facts: Facts) -> str:
    """The sheets' `name` while one holds. Nobody else's id is a word to hide (sheet_page.py says so too)."""
    return next((str(s.fields["name"]) for s in rows if facts.holds(s.when)), person.capitalize())


def word(catalogue: Catalogue, facts: Facts, state: str, value: Value) -> Answer:
    """A state's value as the first of EN154's words that exists. Raises NoNumber."""
    name = str(value).lower() if isinstance(value, bool) else str(value)
    rows = catalogue.called
    for row in (f"value:{state}={name}", f"value:{state.rpartition('_')[0]}={name}", f"value:*={name}"):
        if row in rows:
            return rows[row]
    if name == PLAYER and f"person:{name}" in rows:
        return rows[f"person:{name}"]
    if PersonId(name) in catalogue.people:
        return called(catalogue.named.get(name, ()), name, facts)
    if f"skill:{name}" in rows:
        return rows[f"skill:{name}"]
    if name.isdecimal():
        return Fraction(name)
    raise NoNumber(f"no word for {state}={name}")
