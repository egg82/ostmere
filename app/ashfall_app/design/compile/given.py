"""What the design ruled the game's own to keep, and no sheet declares (EN14)."""
from collections.abc import Iterable

from ..ids import PersonId, StateId
from ..records import Question, StateDef, StateKind

GIVEN = (StateId("game:mark"), StateId("game:furthest_paces"), StateId("game:sorrel_answer"))
"""The names are the ones the sheets' sums and targets already use."""
ASKER = PersonId("sorrel")


def given(questions: Iterable[Question]) -> dict[StateId, StateDef]:
    """The game sets all three. `game:mark` is one for each walker, 0 to 100, and `game:furthest_paces` a count.
    `game:sorrel_answer` is no count: it keeps the last question of that person's that the player answered and which answer
    it was, as `<question>/<answer>`, and nothing until one is."""
    mark, furthest, answered = GIVEN
    answers = tuple(f"{q.id}/{a.id}" for q in questions if ASKER in q.who for a in (*q.answers, *q.changes))
    counts = {i: StateDef(i, StateKind.COUNT, (), 0, None, measured=True) for i in (mark, furthest)}
    return counts | {answered: StateDef(answered, StateKind.CHOICE, tuple(dict.fromkeys(answers)), None, None, measured=True)}
