"""How many there are now of one thing that a rate counts."""
from collections.abc import Callable, Mapping, Sequence

from ...design.conditions import Fact
from ...design.effects import CardTarget, CrewTarget, Effect, Measured, On, StateTarget, StoreTarget, Target
from ...design.facts import KeptFacts
from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ...design.cards import Crew
from ..state import Economy

COUNTS: Mapping[Target, Callable[[Economy], int]] = {Measured("game:dark_now"): lambda economy: int(economy.time >= economy.dusk)}
"""What the town counts for itself, by the word a rate counts it with."""
ROAD_LAMPS, BRIGHT_LAMPS = Measured("game:road_lamps"), Measured("game:road_lamps_bright")
PLAIN_LAMPS = StateTarget(StateId("lamps_plain"))
SPACED = {"third": 4, "second": 6, "every": 12}
"""The road's lamps by `spacing`, as iv-7's sums have them. A town told none has the state's start, `second`."""
DIMMED = {"none": 0, "one": 1, "two": 2}
FAR_PAIR = 2
FAR_LAMPS, TANKED = StateId("far_lamps"), "tanked"
"""The far pair, and a tally: the dusk at which their own tank was last drawn on for a night of theirs (EN130)."""
LAMP_OIL_TARGET = StoreTarget(StoreId("lamp_nights"))


def count_of(target: Target, economy: Economy, facts: KeptFacts, crews: Sequence[Crew]) -> int:
    """A crew is as many as its record's `size` says. What only the game counts (`Measured`, with the item that owes each) and COUNTS
    hasn't comes to none, so its rates stand still until then."""
    if target in COUNTS:
        return COUNTS[target](economy)
    if target in (ROAD_LAMPS, BRIGHT_LAMPS):
        return _road_lamps(facts, target == BRIGHT_LAMPS)
    if isinstance(target, StateTarget):
        n = _whole(facts.value((Fact.STATE, target.state)))
        return max(0, n - _dark(facts)) if target == PLAIN_LAMPS else n
    if isinstance(target, CardTarget):
        return _whole(facts.value((Fact.STAGE, target.card)))
    if isinstance(target, CrewTarget):
        size = next((c.size for c in crews if c.crew == target.crew and facts.holds(c.when)), None)
        return _whole(facts.value((Fact.STATE, size)) if isinstance(size, str) else size)
    return 0


def less_tank_fed(effect: Effect, economy: Economy, facts: KeptFacts) -> KeptFacts:
    """A pair that burns its own tank tonight is off what the town's store feeds, as a dark pair is."""
    if economy.tallies.get(TANKED) != economy.dusk or effect.on is not On.NEED or LAMP_OIL_TARGET not in effect.reaches:
        return facts
    return facts.supposing({(Fact.STATE, FAR_LAMPS): "dark"})


def _road_lamps(facts: KeptFacts, bright: bool) -> int:
    """What EN129 leaves lit of the lamps at the spacing that is set. The dimmed ones are the furthest, as the dark ones are."""
    lamps = SPACED.get(str(facts.value((Fact.STATE, "spacing"))), SPACED["second"])
    if facts.value((Fact.STATE, "lamps_lit")) == "second":
        lamps //= 2
    out = max(_dark(facts), DIMMED.get(str(facts.value((Fact.STATE, "dimmed"))), 0) if bright else 0)
    return max(0, lamps - out)


def _dark(facts: KeptFacts) -> int:
    return FAR_PAIR if facts.value((Fact.STATE, FAR_LAMPS)) == "dark" else 0


def _whole(value: object) -> int:
    return value if isinstance(value, int) else 0
