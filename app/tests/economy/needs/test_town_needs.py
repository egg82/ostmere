"""The town's needs (EN56; format.md, "Standing cards"): being away is the same as staying, over fires that go out and a pot that runs dry
and is filled again."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.design.parts.town_needs import FiresOut, NeedOn, StoreEmpty, TownNeed
from ashfall_app.economy.needs.town import slower
from ashfall_app.economy.state import AmountMark, Day, OnStore, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import Played, line, rate, small, there, through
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


def begun() -> Played:
    return town(made(), mix("digging", dig=10_000), days={"m0": "digging", "m1": "digging", PLAYER: Day(None, (filled("meals", "cook"), filled("dry_wood", "dry")))}, facts=COOKED, dry_wood=4, meals=3)


def test_away_is_the_same_as_staying() -> None:
    whole, seen = begun(), set[Fraction]()
    while whole.run(END, seen=lambda at: seen.add(slower(at.town))) is not None:
        pass
    assert {0, 20, 40} <= seen, "neither, one of them, and both"
    parts = begun()
    for stop in range(977, END, 977):
        through(parts, stop)
        parts = Played(parts.economy, made(), COOKED)
    through(parts, END)
    whole.now()
    parts.now()
    assert parts.economy == whole.economy
    assert there(whole.economy, "stone") < 32, "less than two make unslowed"
