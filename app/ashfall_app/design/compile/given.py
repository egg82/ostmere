"""What the design ruled the game's own to keep, and no sheet declares (EN14)."""
from ..ids import StateId
from ..records import StateDef, StateKind

GIVEN = (StateId("game:mark"),)
"""The names are the ones the sheets' sums and targets already use."""


def given() -> dict[StateId, StateDef]:
    """The game sets it. `game:mark` is one for each walker, 0 to 100."""
    return {i: StateDef(i, StateKind.COUNT, (), 0, None, measured=True) for i in GIVEN}
