"""The content file's places on the world map (api/contract/town/map.txt, "MAP"), as Type Objects."""
from typing import Literal

from .entries import Entry, UnlockEntry

type Stamp = Literal["village", "town", "city", "fort", "stronghold", "hill_village", "crossing", "mountain", "range",
                     "forest", "tree", "abbey"]
"""The kind of stamp a place is drawn with. Closed: each kind is art the page owns (tools/mapstamps.py), so a new one is
art and page work as well as content."""

MAP_REACH = 8
"""The farthest a place lies from the town, in cells each way."""


class StampChangeEntry(Entry):
    """A stamp a place takes on once `after` is held; the latest one in the place's list whose unlock is held wins."""

    kind: Stamp
    after: UnlockEntry
    cold: bool = False
    """Drawn in the dimmed ink of a place gone cold, not the ink of what was found (or, for the town, its own warm one)."""


class PlaceEntry(Entry):
    """One place on the world map, drawn once view.unlocked holds `reveal`. `at` is [east, north] in whole cells from the
    town at [0, 0]: roughly where, since the page places the art."""

    id: str
    stamp: Stamp
    at: tuple[int, int]
    reveal: UnlockEntry
    label_key: str | None = None
    """None for a place drawn unnamed (a forest, a range)."""
    labelled_after: UnlockEntry | None = None
    """When set, the place is drawn unlabelled until this unlock is held, then takes its label_key. A reveal's kinds."""
    stamps: list[StampChangeEntry] = []
    """Later stamps, each shown once its unlock is held, the latest held winning; `stamp` is the one before any. A reveal's kinds."""
    over: str | None = None
    """The id of the place whose cell this one shares, drawn as a stamp on its stamp: the only way two places hold one cell."""
    walks: list[str] = []
    """The hands' walk cards that go to this place, in the order the map lists them: each a card of the player's own with
    no town lane (its town twins go with it). The map shows each once it is unlocked, with its time, inputs and odds."""
