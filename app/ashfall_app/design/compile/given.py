"""What the design ruled the game's own to keep, and no sheet declares (EN14)."""
from ..ids import StateId
from ..records import StateDef, StateKind

GIVEN = {i: StateDef(i, kind, (), start, None, measured=True) for i, kind, start in (
    (StateId("game:mark"), StateKind.COUNT, 0),
    (StateId("game:furthest_paces"), StateKind.COUNT, 0),
    (StateId("game:sorrel_answer"), StateKind.CHOICE, None))}
"""`game:mark` is one for each walker, 0 to 100. The names are the ones the sheets' sums and targets already use."""
