"""What a standing card counts down and never stops for: one of it for so many the card makes, down to none (format.md, `thins`)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.limits.pools import MADE, left_standing
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import OPENS_WITH
from tests.economy.small import DAY, HOUR, OPEN, Number, begun, line, rate, small, there, through
from tests.economy.towns import holding

NEAR = StateId("near_trees")


def trees(burned: int, *cards: str) -> Catalogue:
    """Five loads of them. A hand-hour at each card makes 12 of wood, and a load is 24."""
    five = replace(rate("near", On.STORE, "game:near_trees", 5, Per.ONCE, Do.SET, unit="loads"), of="near_trees")
    cutters = [line(name, {"wood": 12}) for name in cards]
    thinning = tuple(replace(c, standing=replace(c.standing, thins=((NEAR, 24),))) for c in cutters if c.standing)
    return small(five, rate("fire", On.NEED, "wood", burned), cards=thinning)


def left(made: Catalogue, economy: Economy) -> int | None:
    return left_standing(plan_of(made), economy.tallies, NEAR)


def after(made: Catalogue, hands: Mapping[str, Number], *times: int) -> Loop:
    loop = begun(holding(wood=0), made, OPEN, hands)
    for to in times:
        through(loop, to)
    return loop


def test_one_goes_for_every_so_many_made_and_the_work_goes_on_past_the_last() -> None:
    made = trees(12, "cut")
    assert [left(made, after(made, {"cut": 1}, h * HOUR).economy) for h in (0, 1, 2, 5, 6, 9, 10, 11, 40)] == [5, 5, 4, 3, 2, 1, 0, 0, 0]
    assert [x.gets for x in after(made, {"cut": 1}, 40 * HOUR).now().table.lines if x.source == "cut"] == [12]


def test_every_card_that_thins_them_counts_and_one_that_does_not_never_does() -> None:
    made = trees(48, "cut", "fell")
    more = replace(made, cards={**made.cards, "haul": line("haul", {"wood": 12})})
    economy = after(more, {"cut": 1, "fell": 1, "haul": 1}, 4 * HOUR).economy
    assert left(more, economy) == 1 and {name for name in economy.tallies if name.startswith(MADE)} == {MADE + "cut", MADE + "fell"}


def test_what_finds_no_room_is_left_standing() -> None:
    """Nothing burns any, so no more than the store holds is ever cut."""
    made = trees(0, "cut")
    economy = after(made, {"cut": 1}, 9 * DAY).economy
    held = there(economy, "wood")
    assert held == OPENS_WITH and left(made, economy) == 4


def test_a_cut_anywhere_in_the_time_gives_the_same_count() -> None:
    """The store fills on the way: 36 in it and 15 burned are two loads and a part."""
    made, some, end = trees(1, "cut"), {"cut": Fraction(5, 7)}, 15 * HOUR + 7
    whole = after(made, some, end).economy
    assert after(made, some, 1, 7, HOUR + 1201, 4 * HOUR - 1, 5 * HOUR, 8 * HOUR + 7, end).economy == whole
    assert left(made, whole) == 3


def test_the_real_card_thins_the_real_trees(made: Catalogue) -> None:
    [cutting] = [c for c in made.cards.values() if c.standing and c.standing.thins]
    fire = rate("fire", On.NEED, "damp_wood", 12)
    only = replace(made, cards={cutting.id: cutting}, people={}, effects={e.id: e for e in (made.effects[EffectId("i-1/r_near_trees")], fire)})
    given: dict[Name, Value] = {(Fact.OPENED, "i-1"): True}
    loop = begun(holding(damp_wood=0), only, given, {cutting.id: 1})
    assert left(only, loop.economy) == 60
    through(loop, 7 * HOUR)
    assert left(only, loop.economy) == 57
