"""On the opening's own sheets: the queue's line is cut in on, and a rule's mix is on by the time the hands are free."""
from functools import cache
from itertools import pairwise

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare, MixRule, Otherwise, QueuedRun, QueuedTap
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, SaveMix, SetRules
from ashfall_app.game.api import Done, act, advance, visit
from ashfall_app.game.save import Save, decode, encode
from tests.game.opening.cut_in.test_cut_in_opening import LINE, REST, cut_at
from tests.game.opening.player import catalogue

OTHER, RULED = CardId("forage"), MixId("m")
CUT, UNDER_WAY, END = 3, 23, 60
"""The second of the cut, one at which the run has the hands again (the cure ends at 22, at the pace it began at), and one by which it is done."""


@cache
def ruled() -> Save:
    """The cure has the hands, and the player sets a rule for a mix of another line."""
    made, save = catalogue()[0], cut_at(CUT)[1]
    actions: tuple[Action, ...] = (SaveMix(RULED, (CardShare(OTHER, 10_000),), "m"), SetRules(PLAYER, (MixRule(Otherwise(), RULED),)))
    for action in actions:
        got = act(save, made, CUT, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


def closed(second: int) -> Save:
    return advance(ruled(), catalogue()[0], second).save


@pytest.fixture(scope="session")
def set_up() -> Save:
    """Timed apart from the checks: the first to ask compiles the sheets."""
    return ruled()


def test_the_run_has_the_hands_again_after_the_cure_though_a_rules_mix_is_on(set_up: Save) -> None:
    made, before = catalogue()[0], set_up
    cured = next(t for t in range(CUT + 1, END) if advance(before, made, t).save.economy.cards[REST].stage == 1)
    later = advance(before, made, cured + 1).save.economy
    (cure, was, *_), (run, *_) = before.economy.orders.queue, later.orders.queue
    assert isinstance(cure, QueuedTap) and cure.card == REST
    assert before.economy.days[PLAYER].tap == REST and later.days[PLAYER].tap == LINE
    assert isinstance(was, QueuedRun) and isinstance(run, QueuedRun) and run.done > was.done > 0


@pytest.mark.parametrize(("since", "until"), tuple(pairwise((CUT, UNDER_WAY, 41, END))))
def test_with_the_page_open_it_comes_to_what_it_does_with_the_page_closed(set_up: Save, since: int, until: int) -> None:
    """In three parts, each from where the one before it is held to come to."""
    made, save = catalogue()[0], closed(since) if since > CUT else set_up
    for second in range(since + 1, until + 1):
        save = visit(decode(encode(save)), made, second, False).save
    assert save.economy == closed(until).economy


@pytest.mark.parametrize("cut", [4, 12, 21, 22, 23])
def test_cut_anywhere_the_save_is_the_same(set_up: Save, cut: int) -> None:
    made = catalogue()[0]
    half = advance(set_up, made, cut).save
    assert closed(UNDER_WAY).economy.days[PLAYER].tap == LINE
    for second in (UNDER_WAY, END):
        assert advance(half, made, second).save == closed(second)
