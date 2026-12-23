"""Fields the compile carries that nothing in the engine reads yet, by record type and field, with the item that will. It only gets
shorter: whoever reads a field takes it off."""
from collections.abc import Mapping

from ..cards import Card, Standing
from ..effects import Effect
from ..records import Answer, Blank

FIELDS: Mapping[tuple[type, str], str] = {(Answer, "claimed_by"): "E8", (Effect, "shown_as"): "W1", (Effect, "head_start"): "E3k",
                                          (Effect, "hurt"): "L3k", (Effect, "clears"): "L3k", (Effect, "meant"): "L3k",
                                          (Card, "lesson"): "L3k", (Card, "left"): "L3k",
                                          (Effect, "out_as"): "E5c", (Standing, "thins"): "E5c", (Blank, "zero"): "E9e"}
PASSED: Mapping[tuple[str, str], str] = {("people", "guest"): "402"}
"""The same for what a page's record passes through in `Screen.fields`, by kind and field: here a list by `when`."""
COUNTED: Mapping[str, str] = {"game:short_party": "E5"}
"""What a rate counts by a word the economy has no number for yet. The rates that wait for more than that are in economy/owners.py."""
