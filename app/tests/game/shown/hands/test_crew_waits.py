"""On a crew's own day a line that a dry store holds stays at the share the crew is set to, and says what it is short of (823, SC41)."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import CardShare, Segment
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import RunMix, SaveMix, Why
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import line, units
from tests.game.shown.hands.test_crews_job_shown import QUARRY, crewed
from tests.game.shown.test_people_listed import ANN, BOB, HEARTH, begun, met

SMELT = replace(line(QUARRY.id, {"oil": 1}, {"wood": 1}), doer=QUARRY.doer, work_hh=QUARRY.work_hh)


def smelting() -> Catalogue:
    made = crewed(None, beside=True)
    return replace(made, cards={**made.cards, SMELT.id: replace(SMELT, work_hh=made.cards[CardId("walls")].work_hh)},
                   stores=made.stores | {StoreId("wood"), StoreId("oil")})


def at(wood: int, mixed: bool) -> tuple[Save, Catalogue]:
    made = smelting()
    save = met(begun(made), ANN, BOB)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("wood"): Segment(0, units(wood), 0)}))
    for action in (SaveMix(MixId("m"), (CardShare(SMELT.id, 4_000),)), RunMix(HEARTH, MixId("m"))) if mixed else ():
        done = act(save, made, save.economy.time, action, save.actions)
        assert isinstance(done, Done), done
        save = done.save
    return visit(save, made, save.economy.time + 60, False).save, made


@pytest.mark.parametrize("mixed", [False, True])
def test_a_line_that_waits_stays_on_the_crews_day_and_says_what_it_is_short_of(mixed: bool) -> None:
    save, made = at(0, mixed)
    got = view(save, made)
    [row] = [d for d in got.days if d.who == HEARTH]
    assert (SMELT.id in dict(row.job_parts)) is not mixed
    [(card, why)] = row.line_waits
    assert (card, why.why, [s for s, _ in why.short]) == (SMELT.id, Why.SHORT, ["wood"])
    assert all(d.line_waits == () for d in got.days if d.who != HEARTH)
    [wired] = [d for d in wire_view(got).days if d.owner == HEARTH]
    [waits] = wired.line_waits
    assert [(a.store, a.units) for a in waits.blocked.short] == list(why.short)


def test_a_line_that_runs_says_nothing() -> None:
    save, made = at(1_000, False)
    [row] = [d for d in view(save, made).days if d.who == HEARTH]
    assert row.line_waits == ()
