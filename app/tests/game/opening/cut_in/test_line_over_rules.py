"""A line that the player starts has the hands at once: over a rule's mix, over a job that a rule taps for a need, and over their own job.
Of the two jobs only their own goes to the front of Next: the rule taps its own again."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import MixRule, Otherwise, QueuedRun, QueuedTap, Rule, TapRule
from ashfall_app.game.actions import Action, Send, SetQueue
from ashfall_app.game.api import Done, act, advance, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.opening.cut_in.test_cut_in import FIRST
from tests.game.opening.rules.test_rule_on_need import DOZE, DOZING, TIRED, made, ruled

AT = 2 * HOUR + 60
"""Tired has begun, a minute ago."""


def started(save: Save) -> Save:
    got = act(save, made(), AT, SetQueue((QueuedRun(DOZE), *save.economy.orders.queue), tapped=True), save.actions)
    assert isinstance(got, Done), got
    return got.save


def test_over_a_rules_mix() -> None:
    save = advance(ruled(made(), MixRule(Otherwise(), DOZING.id)), made(), AT).save
    assert save.economy.days[PLAYER].tap is None
    got = started(save).economy
    assert (got.days[PLAYER].tap, got.orders.queue) == (DOZE, (QueuedRun(DOZE, taps=1),))


@pytest.mark.parametrize(("rules", "sends", "behind"), [
    ((TapRule(TIRED, FIRST),), (), ()),
    ((), (Send(FIRST, ()),), (QueuedTap(FIRST, taps=1),))],
    ids=["a rule's job", "their own"])
def test_over_a_job(rules: tuple[Rule, ...], sends: tuple[Action, ...], behind: tuple[QueuedTap, ...]) -> None:
    catalogue = made()
    save = visit(ruled(catalogue, *rules), catalogue, AT, True).save
    for action in sends:
        got = act(save, catalogue, AT, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    assert save.economy.days[PLAYER].tap == FIRST
    after = started(save)
    assert (after.economy.days[PLAYER].tap, after.economy.orders.queue) == (DOZE, (QueuedRun(DOZE, taps=1), *behind))
    assert after.economy.cards[FIRST] == replace(save.economy.cards[FIRST], tapped=False), "what was done of it is kept"
