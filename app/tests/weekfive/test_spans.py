"""The span readings (spans.py) on the engine contract suites' fixture worlds, each shown able to fail: a store's hours
under one item, a standing fight's rounds split by its hold running, a chip's stretches, and the unlock-order check on a
planted fixture whose second-chore cure opens before its chip (week-six plan item 11's Accept)."""
from dataclasses import replace

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, ActionId, AfterTime, AtLeast, CardShare, ChipDef, ChipId, Flow, Mix, Outcome, Rules, Save,
    SaveMix, StandingDef, StoreId, StoreValue, SwitchMix, TapCard, TriggerDef, TriggerId, Unlock, UnlockKind, advance,
    decide, new_save, per_hour,
)
from tests.weekfive import fixtures, spans

drains = fixtures.world("drains_world", "drains")
fixtures.world("town_mix_world", ".")
held = fixtures.world("held_world", ".")
CHIP = ChipId("chip")
H = 3600


def burning(x0: int) -> tuple[Rules, list[Save]]:
    """x at `x0`, burnt at one item an hour, recorded at 0, 1 h and 4 h."""
    r = drains.world(x0=x0, standing=(StandingDef(ActionId("burn"), costs=(Flow(drains.X, per_hour(1)),)),))
    s0 = new_save(r)
    s1 = advance(s0, r, H)
    return r, [s0, s1, advance(s1, r, 4 * H)]


def test_a_store_burnt_down_stands_under_one_item_from_its_crossing():
    r, saves = burning(3 * Q)
    assert spans.hours_under_one(saves, r, drains.X) == 2.0
    assert spans.hours_under_one([saves[0], saves[-1]], r, drains.X) == 2.0, "carried on at the rate it started with"
    r10, saves10 = burning(10 * Q)
    assert spans.hours_under_one(saves10, r10, drains.X) == 0.0
    assert spans.gained(saves, r, drains.X) == -3.0


def test_a_fights_rounds_split_by_its_hold_running():
    """Two hours of RAID with nothing on g (half lost), then two with gh holding g by half again (two in five lost)."""
    r = held.world()
    s0 = new_save(r)
    s1 = advance(s0, r, 2 * H)
    s2 = decide(decide(s1, r, 2 * H, SaveMix(Mix(held.HM, (CardShare(held.GH, 10_000),)))), r, 2 * H, SwitchMix(held.HM))
    s3 = advance(s2, r, 4 * H)
    holders = spans.holders_of(r, "raid")
    assert held.GH in holders and held.PH not in holders and held.HF not in holders
    on, off = spans.split_rounds([s0, s1, s2, s3], r, "raid", spans.ran(holders))
    assert round(on.fought) == 4 and round(off.fought) == 4
    assert round(off.lost / off.fought, 2) == 0.5 and round(on.lost / on.fought, 2) == 0.4
    none, every = spans.split_rounds([s0, s1, s2, s3], r, "raid", spans.ran(()))
    assert none.fought == 0 and round(every.fought) == 8, "no holder named, every stretch is without"


def test_a_stretch_with_the_chip_shown_at_either_end_counts_as_shown():
    r = drains.world(drains.cure(), x0=10 * Q, chips=(ChipDef(CHIP, AtLeast(StoreValue(drains.X), 5 * Q, 5 * Q)),))
    s1 = advance(new_save(r), r, 100)
    s2 = advance(decide(s1, r, 100, TapCard(drains.CURE)), r, 300)
    s3 = advance(s2, r, 400)
    on = spans.shown(r, CHIP)
    assert s1.chips == (True,) and s2.chips == (False,), "the world's premise: the cure took the chip off"
    assert on(s1, s2) and not on(s2, s3)


def chipped(store: StoreId, *triggers: TriggerDef) -> Rules:
    """The drains world with a chip shown while `store` holds five items, and these triggers."""
    return drains.world(drains.cure(), chips=(ChipDef(CHIP, AtLeast(StoreValue(store), 5 * Q, 5 * Q)),), triggers=triggers)


def unlocking(chip_at: int, cure_at: int) -> list[Save]:
    """The cure's chip and the cure each opened by a clock (an opening that holds nothing, so an unlock is kept),
    recorded every 25 s to 200 s."""
    r = replace(chipped(
        drains.X, TriggerDef(TriggerId("t_chip"), AfterTime(chip_at), Outcome(unlocks=(Unlock(UnlockKind.CHIP, CHIP),))),
        TriggerDef(TriggerId("t_cure"), AfterTime(cure_at), Outcome(unlocks=(Unlock(UnlockKind.CARD, drains.CURE),)))),
        opening=())
    out = [new_save(r)]
    for t in range(25, 201, 25):
        out.append(advance(out[-1], r, t))
    return out


def test_the_card_draining_a_chips_store_is_its_cure():
    assert spans.cures_of(chipped(drains.X), CHIP) == (drains.CURE,)
    assert spans.cures_of(chipped(drains.Y), CHIP) == (), "a chip on another store has no cure here"


def test_a_cure_that_opens_before_its_chip_fails_the_unlock_order():
    pair = [(CHIP, drains.CURE)]
    assert spans.cure_order(unlocking(chip_at=100, cure_at=50), pair) != []
    assert spans.cure_order(unlocking(chip_at=100, cure_at=100), pair) == [], "opened together, as the content does"
    assert spans.cure_order(unlocking(chip_at=50, cure_at=100), pair) == []
    assert spans.cure_order(unlocking(chip_at=10**6, cure_at=50), pair) != [], "a cure for a chip never met"
