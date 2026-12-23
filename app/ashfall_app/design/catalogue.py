"""The catalogue: every record of content/reset/sheets, compiled, in one file in the image. Nothing else holds content."""
from collections.abc import Mapping
from dataclasses import dataclass

from ..engine.core.ids import CardId, LineKey, OfferId, StoreId
from .cards import BillLine, Card, Crew
from .conditions import Cases
from .effects import Effect
from .ids import BeatId, EffectId, PersonId, StateId, SumId
from .records import Beat, Line, Question, Screen, Slot, StateDef, Stretch

CATALOGUE_FORMAT = 1


class CatalogueError(ValueError):
    """The sheets don't compile, or a file isn't one this build wrote. `problems` has every one found, by record id."""

    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Sum:
    """One number a line can say, as a tree the compile step parsed. L1 and G4 settle `body`, which must hold no text to
    parse at run time."""

    id: SumId
    body: object


@dataclass(frozen=True)
class Catalogue:
    """Mappings keep story order: stretch, then file, then line."""

    digest: str
    """Of the file. Kept on a save for reports only: a save never needs the catalogue it was made under."""
    stretches: tuple[Stretch, ...]
    states: Mapping[StateId, StateDef]
    beats: Mapping[BeatId, Beat]
    questions: Mapping[OfferId, Question]
    cards: Mapping[CardId, Card]
    crews: tuple[Crew, ...]
    people: Mapping[PersonId, Cases[bool]]
    """The roster, in the order of people.jsonl that empty places are filled in. True while that person's record has them
    in town, the latest stretch's record looked at first; with none that holds they aren't."""
    effects: Mapping[EffectId, Effect]
    bill: tuple[BillLine, ...]
    lines: Mapping[Slot | str, tuple[Line, ...]]
    """By where they play, in the order versions are looked at."""
    line_ids: frozenset[LineKey]
    stores: frozenset[StoreId]
    sums: Mapping[SumId, Sum]
    screens: tuple[Screen, ...]
    reserved: frozenset[str]
    """Ids a release had and this one doesn't. The compile refuses to reuse one (EN77)."""


def compile_sheets(files: Mapping[str, str]) -> bytes:
    """The sheets, as path under content/reset/sheets to text, as the catalogue file. The same files give the same bytes.
    Raises CatalogueError with every fault. The caller reads and writes the disk."""
    raise NotImplementedError


def load_catalogue(raw: bytes) -> Catalogue:
    """The entry point: once, as the process starts. Raises CatalogueError on another CATALOGUE_FORMAT."""
    raise NotImplementedError
