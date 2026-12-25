"""Which carts run on the line, picked on its road's page (SC30, EN144)."""
from ....design.catalogue import Catalogue
from ....design.conditions import Fact
from ....design.ids import StateId
from ....design.records import Screen
from ....design.sides import listed
from ....engine.core.ids import LineKey
from ....story.lines import Holds, fill
from ...work import SettingView
from ..desk import Desk

CARTS = StateId("cart_size")
SIZES = ("big", "small")
"""In the order of the record's lines, one sentence for each."""


def offered(catalogue: Catalogue, facts: Holds) -> Screen | None:
    """The record that opens the setting, while it holds."""
    return next((s for s in catalogue.screens if (s.kind, s.id) == ("screen", "cart_sizes") and facts.holds(s.when)), None)


def picker(d: Desk) -> SettingView | None:
    record = offered(d.catalogue, d.facts)
    if record is None:
        return None
    lines = (d.words.lines[LineKey(str(key))] for key in listed(record.fields["lines"]))
    rows = tuple((size, d.words.own[f"value:{CARTS}={size}"], fill(d.work, line)) for size, line in zip(SIZES, lines, strict=True))
    return SettingView(CARTS, None, str(d.facts.value((Fact.STATE, CARTS))), rows, None)
