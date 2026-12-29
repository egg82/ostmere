"""The last few rate tables, kept from one loop to the next. A table is made from nothing but what is asked, most events change none of it, and
a step of the story begins a loop of its own."""
from ..shares import Table
from .balance import table
from .day import Asked

KEPT = 40
"""A request asks after some four towns (alike.py) in turns, and a full one has ten tables."""
_last: tuple[tuple[Asked, Table], ...] = ()


def settled_by(asked: Asked) -> Table:
    global _last
    for known, found in _last:
        if known == asked:
            return found
    found = table(*asked)
    _last = ((asked, found), *_last[:KEPT - 1])
    return found
