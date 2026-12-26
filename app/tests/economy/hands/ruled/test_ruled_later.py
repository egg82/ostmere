"""A line of a later stretch that a rule has the hands on has begun: it goes on to a full store, or to the last of what it takes, and comes
on again once there is a whole thing of room or a whole round of what it takes. Any nearer, and it would turn on and off each second."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.effects import Effect, On
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, OnStore, TapRule
from tests.economy.hands.ruled.test_ruled_line_full import FILL, WATTLE, WEAVE, lost, room, ruled
from tests.economy.hands.test_hands import DIG
from tests.economy.small import HOUR, Played, line, rate, small, there, through
from tests.economy.towns import units

FEW = TapRule(OnStore(WATTLE, False, AmountMark(units(10)), AmountMark(units(10))), WEAVE)
HOURS = 8


def later(*effects: Effect, takes: Mapping[str, int], rule: TapRule = FILL, wattle: int = 8, wood: int = 900) -> Played:
    """Four an hour, into room for ten."""
    made = small(room("wattle", 10), room("wood", 1000), room("stone", 1000), *effects, cards=(DIG, line("weave", {"wattle": 4}, takes)))
    return ruled(made, rule, wattle=units(wattle), wood=wood)


def turned(loop: Played, store: str) -> tuple[list[int], int]:
    """What the store held as the rule's line came on or let go, in thousandths, and how often the loop stopped."""
    was, out, stops = loop.economy.days[PLAYER].ruled, list[int](), 0

    def look(at: object) -> None:
        nonlocal was, stops
        stops += 1
        if (now := loop.economy.days[PLAYER].ruled) != was:
            was = now
            out.append(round(there(loop.economy, store) * 1000))

    assert loop.run(HOURS * HOUR, seen=look) is None
    return out, stops


@pytest.mark.parametrize("takes", [{}, {"wood": 1}], ids=["nothing", "wood"])
@pytest.mark.parametrize("rule", [FILL, FEW], ids=["another_store", "its_own"])
def test_it_fills_the_store_and_begins_again_a_thing_under(takes: Mapping[str, int], rule: TapRule) -> None:
    turns, stops = turned(later(lost("wattle", 1), takes=takes, rule=rule), "wattle")
    assert turns[:4] == [10_000, 9000, 10_000, 9000] and stops < 10 * HOURS


def test_it_takes_the_last_of_a_store_and_begins_again_with_a_whole_round_of_it() -> None:
    came = rate("came", On.STORE, "wood", 1)
    turns, stops = turned(later(lost("wattle", 6), came, takes={"wood": 1}, wattle=0, wood=2), "wood")
    assert turns[0] == 0 and turns[1] >= 1000 and turns[2] == 0 and stops < 20 * HOURS


@pytest.mark.parametrize("cut", [1, 1799, HOUR + 1])
def test_cut_anywhere_the_save_is_the_same(cut: int) -> None:
    whole, parts = (through(later(lost("wattle", 1), takes={"wood": 1}), at) for at in (HOURS * HOUR, cut))
    for to in range(cut, HOURS * HOUR, cut * 7 + 1000):
        through(parts, to)
    through(parts, HOURS * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
