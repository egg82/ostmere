"""What the design ruled the game's own to keep, and no sheet declares (EN14)."""
from ..ids import StateId
from ..records import StateDef, StateKind

GIVEN = (StateId("game:mark"), StateId("game:furthest_paces"))
"""The names are the ones the sheets' sums and targets already use."""


def given() -> dict[StateId, StateDef]:
    """The game sets both. `game:mark` is one for each walker, 0 to 100, and `game:furthest_paces` a count."""
    return {i: StateDef(i, StateKind.COUNT, (), 0, None, measured=True) for i in GIVEN}
