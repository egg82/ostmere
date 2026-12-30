"""Whose each standing rule is, over the hand-over: the player's own stay theirs, and a crew's stay the crew's."""
from dataclasses import replace

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import Day, MixRule, TapRule
from ashfall_app.engine.core.ids import CardId
from tests.game.opening.test_handover import CREW, LUCY, at_most, before, over


def tap(card: str, level: int) -> TapRule:
    return TapRule(at_most("roots", level, level + 4), CardId(card))


def test_a_rule_keeps_whose_it_is_and_one_that_ends_takes_its_place_out() -> None:
    """In each day: one the player made, one they didn't, one they made that doesn't go over, and one they made after it."""
    rules = (tap("forage", 5), tap("cook_roots", 6), tap("smoke_catch", 7), tap("woodcutting", 8))
    day = Day(None, rules, made=(0, 2, 3))
    was = before("base")
    days = {PLAYER: day, CREW: day}
    got = over(replace(was, economy=replace(was.economy, days=days))).economy.days
    for who in (PLAYER, LUCY):
        assert [type(r) for r in got[who].rules] == [TapRule, TapRule if who == PLAYER else MixRule, TapRule] and got[who].made == (0, 2), who
