"""States that the sheets give a rule and the game counts all the same. The count wins."""
from ..conditions import Fact, Name
from ..ids import StateId
from ..records import StateDef

OF_THE_WORKING = frozenset(StateId(f"fed_{what}") for what in (
    "forge", "wall", "gallery", "yard", "beds", "greens", "post", "floor", "reading", "small", "sick", "trade", "last"))
"""What the working gives each thing. The sheets' rules go by the order as it is set, and the game by the one in force (EN59, EN114)."""

OF_THE_ORDER = frozenset(StateId(name) for name in (
    "chain_is", "pushed", "pushed_2", "pushed_3", "sixth_takes", "fourth_short", "fifth_short", "sixth_short", "list_short", "went_cold"))
"""What the sheets rule from where the player puts each thing. The rule holds, read by the order in force (economy/chain.py)."""

FEEDS = StateId("feeds")
"""How many of the feeds the player set were paid for (EN113). What they are set to is `left_at`."""
OF_STORES = frozenset({StateId("ward_stones")})
"""States that are a store's amount. A card's mark for one is a gift to the store (economy/nights/bound.py), and the story keeps none."""
WORKED_OUT = OF_THE_WORKING | OF_THE_ORDER | OF_STORES | {FEEDS}


def counted(state: StateDef) -> bool:
    """The economy supplies it (economy/measures.py)."""
    return state.measured or state.id in WORKED_OUT


def left_at(state: StateId) -> Name:
    """What its own control, and what pays for it, read a setting by."""
    return (Fact.SET if state == FEEDS else Fact.STATE), state
