"""A mix in the queue runs until the player's skill is at a level, or until a store holds a share of its room (ruling 463)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Op
from ashfall_app.design.effects import Do, Effect, On, Per, SkillTarget
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.state import Day, QueuedMix, SkillAt, StoreShare, Until
from ashfall_app.engine.core.ids import CardId, MixId, SkillId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, mix, on, town
from tests.economy.small import HOUR, OPEN, Played, line, rate, small, there, through

CRAFT = SkillId("craft")
CARVE: Card = replace(line("carve", {"spoons": 1}), skill=(Case(ALWAYS, CRAFT),))
TOP = Effect(EffectId("top"), On.TOP, "craft", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(CRAFT),), sized_hh=Fraction(19))
"""Its levels, the second to the fourth, come at 4, 10 and 19 hours."""
LARGER = Atom(Fact.SEEN, "larger", Op.TRUE)


def room(name: str, whole: int, when: Condition = ALWAYS) -> Effect:
    return rate(name, On.CAP, "wood", whole, Per.STANDING, Do.SET, when)


MADE = small(TOP, room("room", 10), room("more", 20, LARGER), cards=(DIG, CUT, CARVE))


def lined(until: Until, made: Catalogue = MADE) -> Played:
    name = "carve" if isinstance(until, SkillAt) else "cut"
    loop = town(made, mix("dig", dig=10_000), mix(name, **{name: 10_000}), days={PLAYER: Day(mix("dig").id)}, facts=OPEN)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=(QueuedMix(MixId(name), until),)))
    return loop


def is_on(loop: Played) -> CardId:
    return next(iter(on(loop)[PLAYER]))


def test_it_runs_until_the_skill_is_at_the_level() -> None:
    loop = through(lined(SkillAt(CRAFT, 3)), 10 * HOUR - 1)
    assert is_on(loop) == "carve" and len(loop.economy.orders.queue) == 1
    assert is_on(through(loop, 10 * HOUR)) == "dig" and loop.economy.orders.queue == ()


def test_it_runs_until_the_store_holds_that_share_of_its_room_in_whole_things() -> None:
    """A quarter of 10 is 2.5, which is there with the third."""
    for share, hours in ((2500, 3), (5000, 5), (10_000, 10)):
        loop = through(lined(StoreShare(StoreId("wood"), share)), hours * HOUR - 1)
        assert is_on(loop) == "cut", share
        assert is_on(through(loop, hours * HOUR)) == "dig" and there(loop.economy, "wood") == hours


def test_the_share_is_of_the_room_there_is_now() -> None:
    loop = through(lined(StoreShare(StoreId("wood"), 5000)), 4 * HOUR)
    loop.given = {**loop.given, (Fact.SEEN, "larger"): True}
    loop.put()
    assert is_on(through(loop, 10 * HOUR - 1)) == "cut"
    assert is_on(through(loop, 10 * HOUR)) == "dig" and there(loop.economy, "wood") == 10


@pytest.mark.parametrize("cut", [1, 3 * HOUR - 1, 3 * HOUR, 4 * HOUR + 7, 10 * HOUR])
@pytest.mark.parametrize("until", [SkillAt(CRAFT, 2), StoreShare(StoreId("wood"), 2500)])
def test_cut_anywhere_the_save_is_the_same(until: Until, cut: int) -> None:
    whole, parts = (through(lined(until), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy and whole.economy.orders.queue == ()
