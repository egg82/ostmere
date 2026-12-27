"""A tap while the hands are on something, a line's run too, as main has it: over a mix it goes at once, and what was tapped keeps the hands (main's invariant 20)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import AmountMark, CardShare, OnStore, QueuedRun, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR, line
from tests.game.joined import book, job, start

LINE, OTHER, JOB, DEAR = (CardId(c) for c in ("line", "other", "job", "dear"))


def made() -> Catalogue:
    lines = (replace(line(name, {"dry_wood": 1}), stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(1)),)) for name in ("line", "other"))
    jobs = (replace(job(name, 3, needs=needs), stages=None, again=Again.TAP, stretch=OPENING) for name, needs in (("job", None), ("dear", {"ore": 50})))
    return replace(book(*lines, *jobs), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def after(save: Save, catalogue: Catalogue, *actions: Action) -> Save:
    for action in actions:
        got = act(save, catalogue, HOUR, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


def lacks(save: Save, catalogue: Catalogue, card: CardId) -> Refusal | None:
    return next(c.lacks for c in view(save, catalogue).cards if c.card == card)


def test_over_a_mix_and_an_entry_that_waits_it_has_the_hands_at_once() -> None:
    """The entry before it can't begin, and stays in the queue behind it."""
    catalogue, waits = made(), QueuedTap(DEAR)
    save = visit(start(catalogue), catalogue, HOUR, True).save
    save = after(save, catalogue, SaveMix(MixId("m"), (CardShare(OTHER, 10_000),), "m"), RunMix(PLAYER, MixId("m")), SetQueue((waits,)))
    assert save.economy.days[PLAYER].tap is None and lacks(save, catalogue, LINE) is None
    save = after(save, catalogue, SetQueue((QueuedRun(LINE), waits)))
    assert save.economy.days[PLAYER].tap == LINE and save.economy.orders.queue == (QueuedRun(LINE), waits)


@pytest.mark.parametrize(("first", "has"), [(Send(JOB, ()), JOB), (SetQueue((QueuedRun(OTHER),)), OTHER)])
def test_while_a_tapped_card_has_the_hands_it_says_so(first: Action, has: CardId) -> None:
    catalogue = made()
    save = after(visit(start(catalogue), catalogue, HOUR, True).save, catalogue, first)
    assert save.economy.days[PLAYER].tap == has
    assert lacks(save, catalogue, LINE) == Refusal(Why.BUSY, card=has) and lacks(save, catalogue, has) is None


ON = OnStore(StoreId("ore"), False, AmountMark(units(100)), AmountMark(units(200)))


@pytest.mark.parametrize(("runs", "ruled"), [(SetQueue((QueuedRun(LINE),)), False), (SetRules(PLAYER, (TapRule(ON, LINE),)), True)], ids=("entry", "rule"))
def test_a_job_waits_in_next_while_a_lines_run_has_the_hands_and_the_view_says_so(runs: Action, ruled: bool) -> None:
    """After a rule's run it has the place before the rules (914)."""
    catalogue = made()
    save = after(visit(start(catalogue), catalogue, HOUR, True).save, catalogue, runs)
    assert save.economy.days[PLAYER].tap == LINE
    assert lacks(save, catalogue, JOB) == Refusal(Why.BUSY, card=LINE)
    got = after(save, catalogue, Send(JOB, ()))
    assert (got.economy.days[PLAYER].tap, got.economy.orders.queue) == (LINE, (*save.economy.orders.queue, QueuedTap(JOB, taps=1, before_rules=ruled)))


def test_a_job_has_the_hands_at_once_over_a_mix() -> None:
    catalogue = made()
    save = after(visit(start(catalogue), catalogue, HOUR, True).save, catalogue, SaveMix(MixId("m"), (CardShare(OTHER, 10_000),), "m"), RunMix(PLAYER, MixId("m")))
    assert lacks(save, catalogue, JOB) is None
    assert after(save, catalogue, Send(JOB, ())).economy.days[PLAYER].tap == JOB
