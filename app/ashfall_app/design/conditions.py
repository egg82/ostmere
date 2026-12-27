"""The one condition language (EN7), as trees. The meanings are those of tools/reset_sheets/sheet_conditions.py; the text is
parsed once, by the compile step, and the running game never sees it."""
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from functools import cached_property
from typing import Protocol

from ..engine.core.ids import CardId
from .ids import PersonId


class Fact(Enum):
    """The kinds of thing a condition reads. The value is the word before the colon in the sheets, but for OPENED and
    DROPPED."""

    STATE = "state"
    SEEN = "seen"
    WAITS = "waits"
    BEGUN = "begun"
    """A job's first stage is paid for and under way, or somebody has left for it, and on from there (SC81)."""
    DONE = "done"
    STAGE = "stage"
    OPEN = "open"
    DAYS = "days"
    VISITED = "visited"
    SIGN = "sign"
    """Days since a season's sign, by the sign's scene, no further than the day after the last one the player looked in on before
    today (EN63)."""
    SENT = "sent"
    PARTY = "party"
    OPENED = "opened"
    """That a stretch's `opens` has held once, by the stretch's id. The save keeps it, and it never stops holding. No sheet
    writes it: the compile step joins it to what belongs to the stretch."""
    DROPPED = "dropped"
    """That a scene was waiting as a stretch that `drops_waiting` opened, by the scene's id. The save keeps it. No sheet writes
    it: `waits:` reads it."""
    UNPAID = "unpaid"
    """That the line of the season's bill with that id stands unpaid. No sheet writes it: the catalogue joins it to the rule of
    what the line `holds`."""
    SET = "set"
    """What the player left a setting at, where the game counts how much of it is in force: for the setting's own control and what
    pays for it. No sheet writes it."""

    __hash__ = object.__hash__
    """Enum's own is a call in Python for each name that is looked up."""


class Op(Enum):
    TRUE = ""
    """No operator: the fact is set, played, done or open."""
    IS = "="
    IS_NOT = "!="
    AT_LEAST = ">="
    AT_MOST = "<="
    OVER = ">"
    UNDER = "<"


type Value = str | int | bool | None
"""A state's value: a choice, a count, a flag, or None where nothing has set it."""
type Name = tuple[Fact, str]
"""One name a condition reads. A plain str, since the kind says which id it is."""


@dataclass(frozen=True)
class Atom:
    fact: Fact
    name: str
    op: Op = Op.TRUE
    against: str | int | None = None
    """An int for the four orderings, a str for IS and IS_NOT, None for TRUE."""

    @cached_property
    def reads(self) -> frozenset[Name]:
        return frozenset({(self.fact, self.name)})


@dataclass(frozen=True)
class Not:
    part: "Condition"

    @cached_property
    def reads(self) -> frozenset[Name]:
        return self.part.reads


@dataclass(frozen=True)
class Join:
    every: bool
    """True joins with `&`, False with `|`."""
    parts: tuple["Condition", ...]

    @cached_property
    def reads(self) -> frozenset[Name]:
        """Every name in it. Kept, since each reading of a save asks again and a condition never changes."""
        return frozenset[Name]().union(*(part.reads for part in self.parts))


type Condition = Atom | Not | Join

ALWAYS = Join(True, ())


@dataclass(frozen=True)
class Case[T]:
    """One entry of a list read first match first."""

    when: Condition
    value: T


type Cases[T] = tuple[Case[T], ...]
"""First match wins. A plain value in the sheets compiles to one ALWAYS case, so nothing asks which form a field had."""


class Facts(Protocol):
    """What a condition asks of a save. The only way the economy reads the story, and the story the economy. The game's
    implementation keeps each worked-out answer until a name it read changes; what it keeps is never saved."""

    def value(self, name: Name) -> Value | frozenset[str]:
        """A set only for SENT (who is on that job). DAYS, VISITED and SIGN are None before the thing first happened,
        and an ordering against None is false."""
        ...

    def holds(self, when: Condition) -> bool: ...

    def busy(self, person: PersonId) -> CardId | None:
        """The unfinished job that keeps this person: picked for it, along on it, or named for it by a setting. SENT counts
        only those picked."""
        ...


def atoms_of(of: Condition) -> Iterable[Atom]:
    if isinstance(of, Join):
        for part in of.parts:
            yield from atoms_of(part)
    elif isinstance(of, Atom):
        yield of
