"""The cures gate (cures.py) on fixture rules, for a chip shown while a store holds at least a level, cured by a card
that drains the store: tapped whenever ready, it starts within the window, and the chip is off within as many of its
completions as the store's level at the check takes at its drain, the store's own fall counting. Each way the drain
cannot get there fails."""
import pytest

from ashfall_app.engine import (
    ActionId, Amount, AtLeast, CardDef, CardId, ChipDef, ChipId, Flow, Outcome, PacingCurve, Rules, SkillDef, SkillId,
    StandingDef, StoreDef, StoreId, StoreValue, Unlock, UnlockKind, new_save, view,
)
from ashfall_app.engine.core.units import per_hour, units
from tests.dayone.fights import cures

MEND, OTHER, ROOTS = StoreId("mend"), StoreId("other"), StoreId("roots")
DRESS, DIG, HURT = CardId("dress"), CardId("dig"), ChipId("hurt")
LEVEL = 48


def world(drains: StoreId = MEND, drain: int = 8, refill: int = 0, dig_s: int | None = None) -> Rules:
    """HURT shown while MEND holds an item; MEND starts at LEVEL items, a standing action takes one an hour and, with
    `refill`, another puts that many back an hour. DRESS (600 s, uncapped) drains `drain` items of
    `drains`; with `dig_s`, DRESS needs roots and only a DIG of that length makes them."""
    need = Amount(ROOTS, units(1))
    dress = CardDef(DRESS, 600, drains=(Amount(drains, units(drain)),),
                    requires=(AtLeast(StoreValue(ROOTS), need.quantity, need.quantity),) if dig_s else ())
    cards = (dress,) if dig_s is None else (dress, CardDef(DIG, dig_s, outcome=Outcome(stores=(need,))))
    standing = (StandingDef(ActionId("mending"), costs=(Flow(MEND, per_hour(1)),)),
                *((StandingDef(ActionId("worsening"), makes=(Flow(MEND, per_hour(refill)),)),) if refill else ()))
    unlocked = (Unlock(UnlockKind.CHIP, HURT), *(Unlock(UnlockKind.CARD, c.id) for c in cards),
                *(Unlock(UnlockKind.ACTION, s.id) for s in standing))
    return Rules((StoreDef(MEND, units(100), units(LEVEL)), StoreDef(OTHER, units(100), units(LEVEL)),
                  StoreDef(ROOTS, units(10))),
                 (SkillDef(SkillId("k")),), standing, PacingCurve((10**15,)), cards=cards, opening=unlocked,
                 chips=(ChipDef(HURT, AtLeast(StoreValue(MEND), units(1), units(1))),))


def cured(rules: Rules) -> bool:
    save = new_save(rules)
    v = view(save, rules)
    assert HURT in v.chips, "the chip must show for the check to mean anything"
    return cures.cured(save, rules, v, HURT)


@pytest.mark.xfail(strict=True, reason="the gate reads only a cure that clears the chip within its window")
def test_a_card_draining_the_chips_store_cures_it_by_its_completions():
    assert cured(world())


def test_a_drain_of_another_store_does_not_cure_the_chip():
    assert not cured(world(drains=OTHER))


def test_a_store_refilled_faster_than_the_drain_takes_it_is_not_cured():
    assert not cured(world(refill=60))


@pytest.mark.xfail(strict=True, reason="the gate reads only a cure that clears the chip within its window")
def test_a_drain_that_cannot_start_within_the_window_does_not_cure_the_chip():
    assert cured(world(dig_s=60))
    assert not cured(world(dig_s=1200))
