"""The stone heap (i-1 states.jsonl, `heap`): a store that is carried off and never filled. The sheets say on no card and in no
rate that stones come out of it, so this is the one place that does, until a sheet field names the heap a card carries from.
It is not a `takes`: a card that takes nothing keeps its hands at a full store (format.md, "Standing cards")."""
from ...engine.core.ids import CardId, StoreId

HEAP, STONES = StoreId("heap"), StoreId("stones")
"""`nightly` counts in stones (design/records.py)."""
CARRIED = {CardId("scavenge"): (STONES, HEAP)}
"""By standing card: what it makes, and the heap that each one comes out of."""
BEHIND = {made: heap for made, heap in CARRIED.values()}
"""By store: the heap that a night's need of it comes out of, where there isn't enough at home."""
HEAPS = frozenset(BEHIND.values())
