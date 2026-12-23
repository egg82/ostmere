"""What a loop keeps between two askings: the instant, until the economy or a fact changes, and every condition's answer until what it
read does."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.conditions import Atom, Condition, Fact, Name, Op, Value
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.economy.live import LiveFacts
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import OPEN, begun, card, counted, rate, small
from tests.economy.towns import facts_of, holding

GONE: Condition = Atom(Fact.SENT, "walk", Op.IS, "player")
WOOD = StoreId("dry_wood")


def burning() -> Loop:
    """A fire that burns while the player is out on a walk."""
    made = small(rate("fire", On.NEED, "dry_wood", 1, when=GONE), cards=(card("walk"),), counts=("wood_out",))
    return begun(holding(dry_wood=9), made)


def test_nothing_is_worked_out_again_while_nothing_changes() -> None:
    loop = burning()
    assert loop.now() is loop.now()


def test_an_instant_goes_as_somebody_leaves() -> None:
    loop = burning()
    assert WOOD not in loop.now().table.rates
    loop.live.gone(CardId("walk"), (PLAYER,))
    assert loop.now().table.rates[WOOD] == Fraction(-1)


def test_an_instant_goes_with_the_facts_it_was_read_from() -> None:
    loop = burning()
    loop.now()
    loop.live = LiveFacts(loop.plan, facts_of(loop.plan.catalogue, OPEN))
    loop.live.gone(CardId("walk"), (PLAYER,))
    assert loop.now().table.rates[WOOD] == Fraction(-1)


def test_an_instant_goes_with_its_economy() -> None:
    loop = burning()
    assert counted(loop, "wood_out") is False
    loop.economy = replace(loop.economy, stores={**loop.economy.stores, WOOD: put(units(0), 0)})
    assert counted(loop, "wood_out") is True


def test_a_first_count_that_the_save_had_otherwise_changes_what_was_answered_before_it() -> None:
    out, number = StateId("wood_out"), Atom(Fact.STATE, "wood_out", Op.IS, "0")
    made = small(counts=(out,))
    for had, now, tells in ((None, True, True), (True, True, False), (0, False, True)):
        given: dict[Name, Value] = {(Fact.STATE, out): had}
        live = LiveFacts(plan_of(made), facts_of(made, given))
        before = live.holds(number)
        assert live.count({out: now}) == ({(Fact.STATE, out)} if tells else set())
        assert (before, live.holds(number)) == (had == 0 and had is not None, False)
