"""A rule on a store with no limit (SC75: "A store with no limit has numbers alone"), from `act` to the day it rules."""
from dataclasses import replace

import pytest

from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.state import AmountMark, CardShare, MixRule, OnStore, Otherwise
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import RunMix, SaveMix, SetRules
from ashfall_app.game.api import Done, act, advance
from tests.economy.small import HOUR, line, rate
from tests.game.joined import FIRST, book, start

SMELT, IDLE = MixId("smelt"), MixId("idle")
MADE = book(line("smelt", {"fat": 1}, {"ore": 3}), line("doze", {"fat": 1}))
LOOSE = replace(MADE, effects={**MADE.effects, **{EffectId(f"loose_{s}"): replace(rate(f"loose_{s}", On.CAP, s, 0), no_cap=True) for s in ("ore", "fat")}})
"""An ore an hour comes in, the mix takes three for each thing it makes, and neither store has a limit."""


@pytest.mark.parametrize("over,at,until", [(True, 20, 14), (False, 14, 18)])
def test_it_comes_on_and_lets_go_at_its_amounts(over: bool, at: int, until: int) -> None:
    """The one of the two mixes that the rule runs brings the store back from its mark, and the other takes it there."""
    when = OnStore(StoreId("ore"), over, AmountMark(units(at)), AmountMark(units(until)))
    rules = (MixRule(when, SMELT if over else IDLE), MixRule(Otherwise(), IDLE if over else SMELT))
    save = start(LOOSE, ore=0, fat=0)
    for action in (SaveMix(SMELT, (CardShare(CardId("smelt"), 10_000),), "smelt"), SaveMix(IDLE, (CardShare(CardId("doze"), 10_000),), "idle"), RunMix(PersonId("worker"), IDLE),
                   SetRules(PLAYER, rules)):
        got = act(save, LOOSE, FIRST, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    seen: list[tuple[bool, float]] = []
    for step in range(1, 3 * 24 * 12):
        save = advance(save, LOOSE, FIRST + step * HOUR // 12).save
        held, ore = 0 in save.economy.days[PLAYER].on, float(amount_in(save.economy, StoreId("ore"))) / units(1)
        if not seen or seen[-1][0] != held:
            seen.append((held, ore))
    on = [ore for held, ore in seen[1:] if held]
    off = [ore for held, ore in seen[1:] if not held]
    assert len(on) > 1 and len(off) > 1
    assert on == pytest.approx([at] * len(on), abs=0.2) and off == pytest.approx([until] * len(off), abs=0.2)
