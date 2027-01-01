"""Ids the reset adds. Stores, skills, cards, questions, answers, mixes and lines use the engine's (engine/core/ids.py)."""
from collections.abc import Iterable
from typing import NewType

StretchId = NewType("StretchId", str)
OPENING = StretchId("i-0")
"""The stretch before the hand-over. Its cards alone refuse a tap that can't start them (ruling 463)."""
StateId = NewType("StateId", str)
"""One thing the save remembers. A question's own state has the question's id."""
BeatId = NewType("BeatId", str)
PersonId = NewType("PersonId", str)
CrewId = NewType("CrewId", str)
PlaceId = NewType("PlaceId", str)
OutcomeId = NewType("OutcomeId", str)
BillId = NewType("BillId", str)
EffectId = NewType("EffectId", str)
"""Always `<stretch>/<rate id>`, because two stretches use one rate id for different things (EN4). An effect that comes from a
card's `pays` is `<card>/pays/<n>`, and one from an answer's cost `<question>/<answer>/cost/<n>`."""
SumId = NewType("SumId", str)
BUILT = SumId("built")
"""What was finished while the player was away, in their own lines. No sum in the sheets works it out: coming home does."""
"""One compiled `source` sum (content/reset/sheets, the language G4 brings in)."""

ConsumerId = NewType("ConsumerId", str)
"""What draws on a store: a card's id, an effect's, or `game:<name>` for one that only the
economy knows, such as the camp fire."""

PLAYER = PersonId("player")
PLAYER_IS = StateId("player_is")
ON_THE_ROAD = "road"
"""What `PLAYER_IS` says where the player stays away between jobs. On a job it goes on saying they are in town."""
WALK_ALONE = "walk_alone"
"""The scope of a rate that counts only on a walk the player makes alone."""


def alone(people: Iterable[PersonId]) -> bool:
    """The player and nobody else, of those who went or would go."""
    return set(people) == {PLAYER}
KNOWN_OF = "person:"
"""With a person's id after it: where the lines play that say what is known of them (SC52)."""


def person_slot(person: PersonId) -> str:
    return f"{KNOWN_OF}{person}"


ROW_OF = "row:"
"""With a question's id after it: where the lines play that say it in one line, in the closed row of an answered one (SC20)."""

LONG_WORK = "long_work:"
"""With a row after it: where the lines play that say how one row of the town's long work stands (SC52)."""
LONG_WORK_ROWS = ("dead", "paper", "road", "record", "north")
