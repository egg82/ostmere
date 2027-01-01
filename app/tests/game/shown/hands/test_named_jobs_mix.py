"""A job that names one person who isn't the player is theirs to take into a mix, and nobody else's (704, SC30): "Add job" reads it
off `may_add` and `theirs`, a list of mixes off `kept_out`, and an action that would name it on another day is refused as a crew's job is, until it is done."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, PersonId
from ashfall_app.economy.state import CardShare, CardState, Day, Mix, MixRule, Otherwise, QueuedMix, StoreAt
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.actions import Refusal, RunMix, SetQueue, SetRules, Why
from ashfall_app.game.api import act, view
from ashfall_app.game.save import Save
from tests.game.shown.hands.test_crews_mixes import A, up_to_date
from tests.game.shown.test_people_listed import ANN, DIG, SAW, game, met
from tests.game.shown.test_view_small import WOOD, begun


@cache
def made() -> Catalogue:
    small = game(DIG, SAW)
    cards = {c: replace(small.cards[c], stretch=OPENING) for c in (DIG, SAW)}
    cards[SAW] = replace(cards[SAW], doer=ByCrew(PersonTarget(ANN)), standing=None, stages=1, work_hh=(Case(ALWAYS, 100),))
    return replace(small, cards={**small.cards, **cards})


def holding(days: dict[PersonId, Day] | None = None) -> Save:
    save = up_to_date(met(begun(made()), ANN))
    return replace(save, economy=replace(save.economy, mixes=(Mix(A, "a", (CardShare(SAW, 10_000),)),), days=days or {},
                                         cards={SAW: CardState(work=Segment(0, 0, 0))}))


def answered(save: Save, who: PersonId, action: int) -> Why | None:
    queued = [SetQueue((QueuedMix(A, StoreAt(WOOD, 100)),))] if who == PLAYER else []
    did = [RunMix(who, A), SetRules(who, (MixRule(Otherwise(), A),)), *queued][action]
    got = act(save, made(), save.economy.time, did, save.actions)
    return got.why if isinstance(got, Refusal) else None


@pytest.mark.parametrize("action", [0, 1, 2], ids=["run", "rule", "queue"])
def test_no_action_puts_it_on_the_players_day(action: int) -> None:
    save = holding()
    done = replace(save, economy=replace(save.economy, cards={SAW: CardState(stage=1)}))
    assert (answered(save, PLAYER, action), answered(done, PLAYER, action)) == (Why.NOT_OFFERED, None)


def test_only_their_row_may_add_it() -> None:
    got = view(holding({ANN: Day(None)}), made())
    assert {d.who: SAW in d.may_add for d in got.days} == {PLAYER: False, ANN: True}
    assert {d.who: d.kept_out for d in got.days} == {PLAYER: (SAW,), ANN: ()}
    assert [c.theirs is not None for c in got.cards if c.card == SAW] == [True]


@pytest.mark.parametrize(("named", "cannot"), [(PLAYER, (SAW,)), (ANN, ())])
def test_whoever_stands_idle_on_a_job_that_names_another_is_told_so(named: PersonId, cannot: tuple[CardId, ...]) -> None:
    small = made()
    card = replace(small.cards[SAW], doer=ByCrew(PersonTarget(named)))
    save = holding({ANN: Day(A)})
    dry = replace(save, economy=replace(save.economy, cards={}))
    day = next(d for d in view(dry, replace(small, cards={**small.cards, SAW: card})).days if d.who == ANN)
    assert (day.idle, day.cannot) == (True, cannot)
