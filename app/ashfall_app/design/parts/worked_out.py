"""States that the sheets give a rule and the game counts all the same. The count wins."""
from ..ids import StateId
from ..records import StateDef

OF_THE_WORKING = frozenset(StateId(f"fed_{what}") for what in (
    "forge", "wall", "gallery", "yard", "beds", "greens", "post", "floor", "reading", "small", "sick", "trade", "last"))
"""What the working gives each thing. The sheets' rules go by the order as it is set, and the game by the one in force (EN59, EN114)."""


def counted(state: StateDef) -> bool:
    """The economy supplies it (economy/measures.py)."""
    return state.measured or state.id in OF_THE_WORKING
