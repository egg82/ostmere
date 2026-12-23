"""Start on a line of the mix while the hands are on something, as main has it: over a mix it goes at once, and a tapped card keeps the hands (main's invariant 20)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardShare, QueuedRun, QueuedTap
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, Send, SetQueue, Why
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
    catalogue, waits = made(), QueuedTap(DEAR, 1)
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
