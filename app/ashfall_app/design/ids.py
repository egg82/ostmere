"""Ids the reset adds. Stores, skills, cards, questions, answers, mixes and lines use the engine's (engine/core/ids.py)."""
from typing import NewType

StretchId = NewType("StretchId", str)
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
