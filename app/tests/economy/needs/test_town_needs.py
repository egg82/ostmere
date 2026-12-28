"""The town's needs (EN56; format.md, "Standing cards"): being away is the same as staying, over fires that go out and a pot that runs dry
and is filled again."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, EffectId, StateId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.parts.town_needs import FiresOut, Gives, Meets, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ashfall_app.economy.hands.mixes import runs
from ashfall_app.economy.needs.town import slower
from ashfall_app.economy.settling.instant import Instant
from ashfall_app.economy.state import AmountMark, Day, NeedIs, OnStore, QueuedRun, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import mix, town
from tests.economy.levels.test_levels import leveled
from tests.economy.small import OPEN, Played, card, line, rate, small, there, through
from tests.economy.test_empty_stores import COOKED, HOUR
from tests.economy.towns import units

FIRES = (EffectId("camp"), EffectId("hearth"))
NEEDS = (TownNeed("cold", (NeedOn(FiresOut(1, FIRES), Fraction(10), ALWAYS), NeedOn(FiresOut(2, FIRES), Fraction(20), ALWAYS)), ()),
         TownNeed("hungry", (NeedOn(StoreEmpty(StoreId("meals")), Fraction(20), ALWAYS),), ()))
END = 40 * HOUR


def filled(store: str, card: str) -> TapRule:
    return TapRule(OnStore(StoreId(store), False, AmountMark(units(0)), AmountMark(units(3))), CardId(card))


def made() -> Catalogue:
    lines = [replace(line(name, {store: 6}), work_hh=(Case(ALWAYS, Fraction(1, 6)),)) for name, store in (("cook", "meals"), ("dry", "dry_wood"))]
    found = small(rate("camp", On.NEED, "dry_wood", 1), rate("hearth", On.NEED, "dry_wood", 2), cards=(*lines, line("dig", {"stone": Fraction(2, 5)})), mouths=2)
    return replace(found, town_needs=NEEDS)


def begun(dry_wood: int = 4, meals: int = 3) -> Played:
    return town(made(), mix("digging", dig=10_000), days={"m0": "digging", "m1": "digging", PLAYER: Day(None, (filled("meals", "cook"), filled("dry_wood", "dry")))}, facts=COOKED, dry_wood=dry_wood, meals=meals)


def test_away_is_the_same_as_staying() -> None:
    whole, seen = begun(0, 0), set[Fraction]()
    while whole.run(END, seen=lambda at: seen.add(slower(at.town))) is not None:
        pass
    assert {0, 20, 40} <= seen, "neither, one of them, and both"
    parts = begun(0, 0)
    for stop in range(977, END, 977):
        through(parts, stop)
        parts = Played(parts.economy, made(), COOKED)
    through(parts, END)
    whole.now()
    parts.now()
    assert parts.economy == whole.economy
    assert there(whole.economy, "stone") < 32, "less than two make unslowed"


def waiting_on_need() -> tuple[Catalogue, Played]:
    """The pot is stirred while anybody is hungry, and by no mark of its own."""
    found = leveled(made(), {"hungry": Level(Measures.NEED, "fullness", True, Fraction(0), None)})
    rules = (TapRule(NeedIs(StateId("hungry")), CardId("cook")), filled("dry_wood", "dry"))
    return found, town(found, mix("digging", dig=10_000), days={"m0": "digging", "m1": "digging", PLAYER: Day(None, rules)}, facts=COOKED, dry_wood=4, meals=3)


def test_a_rule_that_a_need_starts_and_ends_is_the_same_away_as_staying() -> None:
    (_, whole), stirred = waiting_on_need(), list[bool]()

    def saw(at: Instant) -> None:
        cooking = runs(at.town, PLAYER).card == CardId("cook")
        if cooking:
            assert Fraction(20) <= slower(at.town), "off as the need ends, in the middle of a round too"
        elif Fraction(20) <= slower(at.town):
            assert runs(at.town, PLAYER).card == CardId("dry"), "a round under way is finished first"
        if stirred[-1:] != [cooking]:
            stirred.append(cooking)

    while whole.run(END, seen=saw) is not None:
        pass
    assert stirred.count(True) > 1, "it comes on, goes and comes again"
    found, parts = waiting_on_need()
    for stop in range(977, END, 977):
        through(parts, stop)
        parts = Played(parts.economy, found, COOKED)
    through(parts, END)
    whole.now()
    parts.now()
    assert parts.economy == whole.economy


def resting(entry: QueuedRun | None) -> tuple[Catalogue, Played]:
    """Two dig and the player rests, by an entry of the queue or by a rule. The town is rested long before the round under way is full."""
    rest = card("rest", standing=Standing((), (), None, None, None, meets=Meets("tired", (Gives(Fraction(12), ALWAYS),))))
    tired = TownNeed("tired", (NeedOn(WorkedOut(Fraction(2)), Fraction(20), ALWAYS),), (CardId("rest"),))
    found = replace(small(cards=(rest, line("dig", {"stone": Fraction(2, 5)})), mouths=2), town_needs=(tired,))
    found = leveled(found, {"tired": Level(Measures.NEED, "energy", True, Fraction(0), None)})
    rules = () if entry else (TapRule(NeedIs(StateId("tired")), CardId("rest")),)
    loop = town(found, mix("digging", dig=10_000), days={"m0": "digging", "m1": "digging", PLAYER: Day(None, rules)})
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=(entry,) if entry else ()))
    return found, loop


@pytest.mark.parametrize("entry", [QueuedRun(CardId("rest"), times=20), None])
def test_a_round_of_rest_ends_with_its_need_away_as_staying(entry: QueuedRun | None) -> None:
    (_, whole), last = resting(entry), dict[int, tuple[bool, int]]()

    def saw(at: Instant) -> None:
        economy = at.town.economy
        done = [*(e.done for e in economy.orders.queue if isinstance(e, QueuedRun)), *economy.days[PLAYER].bars.values(), economy.tallies.get("worked:rest", 0)]
        last[economy.time] = bool(slower(at.town)), sum(done)

    while whole.run(12 * HOUR, seen=saw) is not None:
        pass
    slowed = [on for on, _ in last.values()]
    assert True in slowed and False in slowed[slowed.index(True):], "it came on and ended"
    assert not any(done for on, done in last.values() if not on), "nothing of a round is left once the town is rested"
    found, parts = resting(entry)
    for stop in range(977, 12 * HOUR, 977):
        through(parts, stop)
        parts = Played(parts.economy, found, OPEN)
    through(parts, 12 * HOUR)
    whole.now()
    parts.now()
    assert parts.economy == whole.economy
