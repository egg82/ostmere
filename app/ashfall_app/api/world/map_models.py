"""The world map on the wire (contract/town/map.txt, "MAP"): the content's places. Whether one is revealed is view.unlocked's.
Re-exported from content_models.py."""
from enum import StrEnum

from pydantic import BaseModel

from ..models import Unlock


class Stamp(StrEnum):
    """The kind of stamp a place is drawn with: each is art the page owns (/assets/art/map/manifest.json)."""

    VILLAGE = "village"
    TOWN = "town"
    CITY = "city"
    FORT = "fort"
    STRONGHOLD = "stronghold"
    HILL_VILLAGE = "hill_village"
    CROSSING = "crossing"
    MOUNTAIN = "mountain"
    RANGE = "range"
    FOREST = "forest"
    TREE = "tree"
    ABBEY = "abbey"


class StampChange(BaseModel):
    """A stamp a place takes on once view.unlocked holds `after`."""

    kind: Stamp
    after: Unlock
    cold: bool
    """Drawn in the dimmed ink of a place gone cold."""


class PlaceInfo(BaseModel):
    """A place on the world map, in content order: drawn once view.unlocked holds `reveal`, at whole cells east and north
    of the town (which stands at 0, 0)."""

    place: str
    stamp: Stamp
    east: int
    north: int
    reveal: Unlock
    label_key: str | None
    """The place's name; null for a place drawn unnamed."""
    labelled_after: Unlock | None
    """When set, the name is shown only once view.unlocked holds this; null for a name shown as soon as the place is."""
    stamps: list[StampChange]
    """Later stamps in order: the place is drawn with the last whose `after` view.unlocked holds, else `stamp`; empty for a place whose stamp never changes."""
    over: str | None
    """The place whose cell this one shares, drawn as a stamp on that place's stamp; null for a place alone on its cell."""
    walks: list[str]
    """The hands' cards that walk to this place, in the order the map lists them, each shown once view.unlocked holds it
    with its time, inputs and odds; empty for a place nothing walks to."""
