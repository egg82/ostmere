"""Fields the compile carries that nothing in the engine reads yet, by record type and field, with the item that will. It only gets
shorter: whoever reads a field takes it off."""
from collections.abc import Mapping

from ..cards import Card, Standing
from ..effects import Effect
from ..records import Answer, Screen, StateDef, Stretch

FIELDS: Mapping[tuple[type, str], str] = {
    (Card, "at_share"): "E3", (Standing, "share_to"): "E3",
    (Stretch, "drops_waiting"): "E7", (Answer, "claimed_by"): "E8",
    (StateDef, "goes_out"): "L3", (Effect, "goes_out_with"): "L3", (Effect, "pool"): "L3",
    (Card, "spot"): "P9", (Screen, "goes_with"): "P9", (Screen, "idle"): "P9", (Screen, "instead"): "P9"}
PASSED: Mapping[tuple[str, str], str] = {("pages", "name"): "P9", ("pages", "picture"): "P9"}
"""The same for what a page's record passes through in `Screen.fields`, by kind and field: here a list by `when`."""
COUNTED: Mapping[str, str] = {"game:short_party": "E5"}
"""What a rate counts by a word the economy has no number for yet. The rates that wait for more than that are in economy/owners.py."""
