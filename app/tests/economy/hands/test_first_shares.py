"""The share of the player's day that a card starts with (i-2, r_hand_share), which they can move after."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Op, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import OPEN, Number, Played, line, rate, small, went
from tests.economy.towns import holding

FOG = (Fact.STATE, "fog")


def starts_with(name: str, percent: Number, fog: str) -> Effect:
    when = Atom(Fact.STATE, "fog", Op.IS, fog)
    return replace(rate(name, On.SHARE, "x", percent, Per.ONCE, Do.SET, when, (CardTarget(CardId("warm")),), "percent"),
                   reaches=(PersonTarget(PLAYER),))


TOWN = small(starts_with("some", 17, "hand"), starts_with("none", 0, "cover"),
             cards=tuple(line(c, {c: 1}) for c in ("warm", "cut", "dig")), stores=("warm", "cut", "dig"))


def told(loop: Played, fog: Value) -> Played:
    return went(Played(loop.economy, TOWN, {**OPEN, FOG: fog}), 1)


def set_to(fog: Value, **bp: int) -> Played:
    mix = Mix(MixId("own"), "own", tuple(CardShare(CardId(c), n) for c, n in bp.items()))
    return told(Played(replace(holding(), mixes=(mix,), days={PLAYER: Day(mix.id)}), TOWN, OPEN), fog)


def shares(loop: Played) -> dict[str, int]:
    return {part.card: part.share_bp for part in loop.economy.mixes[0].parts if isinstance(part, CardShare)}


@pytest.mark.parametrize(("before", "after"), [
    ({"cut": 5000}, {"cut": 5000, "warm": 1700}),
    ({"cut": 5000, "dig": 5000}, {"cut": 5000, "dig": 3300, "warm": 1700}),
    ({"cut": 9000, "dig": 1000}, {"cut": 8300, "warm": 1700}),
    ({"warm": 500, "cut": 9500}, {"warm": 1700, "cut": 8300}),
])
def test_idle_time_goes_first_and_then_the_last_of_the_mix(before: dict[str, int], after: dict[str, int]) -> None:
    loop = set_to("hand", **before)
    assert shares(loop) == after
    assert loop.now().table.each[PLAYER][CardId("warm")] == Fraction(17, 100)


def test_it_is_set_once_and_the_player_can_move_it() -> None:
    loop = set_to("hand", cut=5000)
    moved = replace(loop.economy.mixes[0], parts=(CardShare(CardId("cut"), 5000), CardShare(CardId("warm"), 200)))
    loop.economy = replace(loop.economy, mixes=(moved,))
    assert shares(told(loop, "hand")) == {"cut": 5000, "warm": 200}


def test_another_answer_sets_it_afresh() -> None:
    off = told(set_to("hand", cut=5000), "cover")
    assert shares(off) == {"cut": 5000}
    assert shares(told(off, "hand")) == {"cut": 5000, "warm": 1700}


def test_with_no_mix_it_waits_for_one() -> None:
    loop = told(Played(holding(), TOWN, OPEN), "hand")
    assert not loop.economy.mixes
    loop.economy = replace(loop.economy, mixes=(Mix(MixId("own"), "own", ()),), days={PLAYER: Day(MixId("own"))})
    assert shares(told(loop, "hand")) == {"warm": 1700}


def test_the_real_sheets_have_two_and_both_are_one_cards(made: Catalogue) -> None:
    found = {e.id: (e.amount, e.within) for e in plan_of(made).first_shares}
    stone = (CardTarget(CardId("hand_on_stone")),)
    assert found == {EffectId("i-2/r_hand_share"): (17, stone), EffectId("i-2/r_hand_share_none"): (0, stone)}
