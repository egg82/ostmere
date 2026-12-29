"""The sheets of the drawn map (SC34), each place on them in pixels of a drawing 960 wide and 832 high, from its top left."""
from dataclasses import dataclass
from enum import Enum

from ..conditions import Cases, Condition
from ..ids import PlaceId

type Point = tuple[int, int]
type Points = tuple[Point, ...]


class Shape(Enum):
    """What the points of something drawn are."""

    AT = "at"
    """Its middle, the one point."""
    LINE = "line"
    """What it runs through, in order."""
    BOX = "box"
    """The two corners of what it fills, the top left first."""


@dataclass(frozen=True)
class MapMark:
    """A place to press, once its page has opened."""

    place: PlaceId
    when: Condition
    at: Cases[Point]


@dataclass(frozen=True)
class MapName:
    """Words written on the drawing, which can't be pressed."""

    text: str
    """The id of its words, as `Catalogue.called` has it."""
    when: Condition
    at: Cases[Point]


@dataclass(frozen=True)
class Ground:
    """One thing drawn."""

    id: str
    when: Condition
    shape: Shape
    points: Cases[Points]


@dataclass(frozen=True)
class Lamps:
    """The cold road's cairns, in order from the city's gate."""

    when: Condition
    line: Points


class RimEnd(Enum):
    """Where a part of the Rim stops short of its line's end."""

    LAMP_REACHED = "lamp_reached"
    """At the last lamp the light gets to."""


@dataclass(frozen=True)
class RimPart(Ground):
    """Clear ground to each side of where it is, while its `when` holds."""

    to: RimEnd | None


@dataclass(frozen=True)
class MapSheet:
    """What is on it holds from its own `when`, with the sheets' `until` already joined to that."""

    id: str
    title: str
    """The id of its words, as `Catalogue.called` has it."""
    when: Condition
    shows: Cases[str]
    """What a player who can't see it is told."""
    marks: tuple[MapMark, ...]
    names: tuple[MapName, ...]
    ground: tuple[Ground, ...]
    """The first is at the bottom."""
    lamps: Lamps | None = None
    rim: tuple[RimPart, ...] = ()
    rim_from: Condition | None = None
    """When the Rim is first drawn."""
    rim_dunes: Condition | None = None
    """While it holds, low dunes run round the outside of the Rim's line."""
