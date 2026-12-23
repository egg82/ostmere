"""How many there are now of one thing that a rate counts."""
from collections.abc import Callable, Mapping, Sequence

from ...design.conditions import Fact
from ...design.effects import CardTarget, CrewTarget, Measured, StateTarget, Target
from ...design.facts import KeptFacts
from ...design.cards import Crew
from ..state import Economy

COUNTS: Mapping[Target, Callable[[Economy], int]] = {Measured("game:dark_now"): lambda economy: int(economy.time >= economy.dusk)}
"""What the town counts for itself, by the word a rate counts it with."""


def count_of(target: Target, economy: Economy, facts: KeptFacts, crews: Sequence[Crew]) -> int:
    """A crew is as many as its record's `size` says. What only the game counts (`Measured`, with the item that owes each) and COUNTS
    hasn't comes to none, so its rates stand still until then."""
    if target in COUNTS:
        return COUNTS[target](economy)
    if isinstance(target, StateTarget):
        return _whole(facts.value((Fact.STATE, target.state)))
    if isinstance(target, CardTarget):
        return _whole(facts.value((Fact.STAGE, target.card)))
    if isinstance(target, CrewTarget):
        size = next((c.size for c in crews if c.crew == target.crew and facts.holds(c.when)), None)
        return _whole(facts.value((Fact.STATE, size)) if isinstance(size, str) else size)
    return 0


def _whole(value: object) -> int:
    return value if isinstance(value, int) else 0
