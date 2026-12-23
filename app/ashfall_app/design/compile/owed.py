"""Fields the compile carries that nothing in the engine reads yet, by record type and field, with the item that will. It only gets
shorter: whoever reads a field takes it off."""
from collections.abc import Mapping

from ..cards import Card, Standing
from ..effects import Effect
from ..records import Answer, StateDef, Stretch

FIELDS: Mapping[tuple[type, str], str] = {
    (Card, "at_once"): "E4", (Card, "at_share"): "E3", (Standing, "share_to"): "E3",
    (Stretch, "drops_waiting"): "E7", (Answer, "claimed_by"): "E8",
    (StateDef, "goes_out"): "L3", (Effect, "goes_out_with"): "L3", (Effect, "pool"): "L3"}
COUNTED: Mapping[str, str] = {"game:short_party": "E5"}
"""What a rate counts by a word the economy has no number for yet. The rates that wait for more than that are in economy/owners.py."""
