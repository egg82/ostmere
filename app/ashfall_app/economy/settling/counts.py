"""How many there are now of one thing that a rate counts."""
from collections.abc import Callable, Mapping

from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import CardTarget, Effect, Measured, On, StateTarget, StoreTarget, Target
from ...design.facts import KeptFacts
from ...design.ids import EffectId, PersonId, StateId
from ...design.scenes.landing import stage_name
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..nights.counted import STRETCHES
from ..cardlife.on_it import on_it
from ..state import Economy

def _beds(economy: Economy) -> int:
    """The town's own beds and those of the kin that stand."""
    there, kin = economy.stores.get(StoreId("beds")), economy.cards.get(CardId("kin_beds"))
    return (there.start_value // QUANTITY_SCALE if there else 0) + (kin.stage if kin else 0)


COUNTS: Mapping[Target, Callable[[Economy], int]] = {Measured("game:dark_now"): lambda economy: int(economy.time >= economy.dusk),
                                                    Measured("game:quickened_beds"): _beds}
"""What the town counts for itself, by the word a rate counts it with."""
ROAD_LAMPS, BRIGHT_LAMPS = Measured("game:road_lamps"), Measured("game:road_lamps_bright")
HAND_LAMPS = Measured("game:road_lamps_by_hand")
"""Until the cold has a way of its own, each lamp on the road is a plain one warmed by hand. The far pair isn't, once `road_oil` is
set."""
SUNK_STONE, SUNK_BRUSH = Measured("game:stone_stretches_sunk"), Measured("game:brush_stretches_sunk")
"""The stretches under the ash. Brush goes under first, as it was laid last."""
PAID_STONE, PAID_BRUSH, PAID = Measured("game:stone_stretches_paid"), Measured("game:brush_stretches_paid"), Measured("game:stretches_paid")
"""The soft stretches that the ash leaves, as the card that holds `relay_rule` is set: `sunk_n` goes by it."""
SAME_AS: Mapping[Target, Target] = {Measured("game:walkers_with_stones"): StateTarget(StateId("coats_stones"))}
"""The words that are one kept state under another name."""
COUNTED: frozenset[Target] = frozenset({*COUNTS, ROAD_LAMPS, BRIGHT_LAMPS, HAND_LAMPS, SUNK_STONE, SUNK_BRUSH, PAID_STONE, PAID_BRUSH, PAID, *SAME_AS})
PLAIN_LAMPS, BOUND_LAMPS = StateTarget(StateId("lamps_plain")), StateTarget(StateId("lamps_bound"))
DIMMED = {"none": 0, "one": 1, "two": 2}
FAR_PAIR = 2
BEACON_SHARE = EffectId("iv-7/r_beacon_share")
FILL_IN, FILLED = CardId("fill_in"), StateId("crew_filled")
LAMPS_BEFORE = "lamps_before_fill_in"
"""A tally: the lamps that stood before the road was filled in (724). Absent on a save that was past that before it was kept."""
FAR_LAMPS, TANKED = StateId("far_lamps"), "tanked"
"""The far pair, and a tally: the dusk at which their own tank was last drawn on for a night of theirs (EN130)."""
LAMP_OIL_TARGET = StoreTarget(StoreId("lamp_nights"))


HAULERS = Measured("game:haulers")


def hauling(economy: Economy, catalogue: Catalogue) -> frozenset[PersonId]:
    """Everybody out on a card whose party carries its loads (the targets' "hauler" row)."""
    states = (state for card, state in economy.cards.items() if card in catalogue.cards and catalogue.cards[card].home_between)
    return frozenset(person for state in states for person in on_it(catalogue, state))


def count_of(target: Target, economy: Economy, facts: KeptFacts) -> int:
    """What only the game counts (`Measured`, with the item that owes each) and COUNTS
    hasn't comes to none, so its rates stand still until then."""
    if target in COUNTS:
        return COUNTS[target](economy)
    target = SAME_AS.get(target, target)
    if target in (ROAD_LAMPS, BRIGHT_LAMPS, HAND_LAMPS):
        return _road_lamps(facts, target == BRIGHT_LAMPS, target == HAND_LAMPS)
    if target in (SUNK_STONE, SUNK_BRUSH):
        sunk, laid = (number(facts.value((Fact.STATE, name))) for name in ("sunk_n", "laid_bundles"))
        return min(sunk, laid) if target == SUNK_BRUSH else max(0, sunk - laid)
    if target in (PAID_STONE, PAID_BRUSH, PAID):
        return _paid(facts, target)
    if isinstance(target, StateTarget):
        n = number(facts.value((Fact.STATE, target.state)))
        if target == BOUND_LAMPS:
            return max(0, n - number(facts.value((Fact.STATE, "lamps_dark"))))
        return max(0, n - _out(facts)) if target == PLAIN_LAMPS else n
    if isinstance(target, CardTarget):
        return number(facts.value((Fact.STAGE, target.card)))
    return 0


def _paid(facts: KeptFacts, which: Target) -> int:
    """The newest go under first, and brush is newer than stone."""
    soft, sunk, laid = (number(facts.value((Fact.STATE, name))) for name in ("soft_n", "sunk_n", "laid_bundles"))
    brush = max(0, min(laid, soft) - sunk)
    return brush if which == PAID_BRUSH else soft - sunk - (brush if which == PAID_STONE else 0)


def unwaited(effect: Effect, facts: KeptFacts) -> int:
    """The stages of its card that a rate's `after` still holds back. A stage with no day kept was done before one was, and has
    waited."""
    after = effect.after
    if after is None or after.card is None or CardTarget(after.card) not in effect.each:
        return 0
    stages = number(facts.value((Fact.STAGE, after.card)))
    days = (facts.value((Fact.DAYS, stage_name(after.card, stage))) for stage in range(1, stages + 1))
    return sum(isinstance(since, int) and since < after.days for since in days)


def less_tank_fed(effect: Effect, economy: Economy, facts: KeptFacts) -> KeptFacts:
    """A pair that burns its own tank tonight is off what the town's store feeds, as a dark pair is."""
    if economy.tallies.get(TANKED) != economy.dusk or effect.on is not On.NEED or LAMP_OIL_TARGET not in effect.reaches:
        return facts
    return facts.supposing({(Fact.STATE, FAR_LAMPS): "dark"})


def counted_for(effect: Effect, facts: KeptFacts) -> KeptFacts:
    """The facts as one rate counts by them. Until the road is relit, the plain lamps that stand in are lit lamps to every rate but the
    player's share of keeping them going, which is off them as off lamps that are out."""
    if effect.id != BEACON_SHARE or not facts.value((Fact.STATE, "crew_relit")) or facts.value((Fact.DONE, "relight_road")):
        return facts
    return facts.supposing({(Fact.STATE, "lamps_dark"): number(facts.value((Fact.STATE, "lamps_gone")))})


def _road_lamps(facts: KeptFacts, bright: bool, warmed: bool = False) -> int:
    """The lamps that stand, less what is out (EN129). The dimmed ones are the furthest, as the dark ones are."""
    lamps = standing(facts)
    if facts.value((Fact.STATE, "lamps_lit")) == "second":
        lamps //= 2
    dimmed = DIMMED.get(str(facts.value((Fact.STATE, "dimmed"))), 0) if bright else 0
    pair = FAR_PAIR if warmed and facts.value((Fact.STATE, "road_oil")) else 0
    return max(0, lamps - max(_out(facts), dimmed, pair))


def lamps_to_keep(economy: Economy, facts: KeptFacts) -> Mapping[str, int]:
    """The lamps that stand, until `fill_in` starts or a crew fills the road in, whichever is first."""
    card = economy.cards.get(FILL_IN)
    started = card is not None and bool(card.stage or card.work)
    lamps = standing(facts)
    return {} if started or not lamps or facts.value((Fact.STATE, FILLED)) else {LAMPS_BEFORE: lamps}


def standing(facts: KeptFacts) -> int:
    return sum(number(facts.value((Fact.STATE, stretch))) for stretch in STRETCHES)


def _out(facts: KeptFacts) -> int:
    """The far pair may be among the lamps that are out, and none comes off twice. A lamp without its lens is out (EN87)."""
    lensless = facts.value((Fact.STATE, "lens_in")) or facts.value((Fact.STATE, "lens_cracked"))
    pair = FAR_PAIR if lensless or facts.value((Fact.STATE, FAR_LAMPS)) == "dark" else 0
    return max(pair, number(facts.value((Fact.STATE, "lamps_dark"))))


def number(value: object) -> int:
    """A count, or a choice whose value is a number, as `late_beds` has it. Anything else comes to none."""
    return value if isinstance(value, int) else int(value) if isinstance(value, str) and value.isdecimal() else 0
