"""A fixture chore whose chip halves the outpost's quarry cards' make (week-eight-plan item 9), as the engine sees it: a
beat's standing on a finite pool piles up ash half an item an hour; a chip shows at 12 ash and halves what the quarry
makes while it shows; the trigger at its first showing opens its cure, a hands card that takes wraps sitting at their
cap and drains the ash. Never a shipped chapter (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, RATE_SCALE, ActionId, Amount, AtLeast, CardDef, CardId, ChipDef, ChipId, Flow, FlowKind,
    Modifier, ModifierKind, Outcome, PacingCurve, RateRef, Rules, SourceId, StandingDef, StoreDef, StoreId, StoreValue,
    TriggerDef, TriggerId, Unlock, UnlockKind,
)

HOUR = 3600
LEFT, ASH, STONE, WRAPS = StoreId("left"), StoreId("ash"), StoreId("stone"), StoreId("wraps")
VENT = ActionId("vent")
QUARRY, HANG = CardId("quarry"), CardId("hang")
CHOKED = ChipId("choked")
SHOWS_AT, QUARRY_MAKES, HALVED_BP = 12, 3, 5000
"""The chip shows at 12 ash, 24 hours from the start; a quarry makes 3 stone; the chip leaves half of it."""
QUARRY_S = 1800
WHEN = AtLeast(StoreValue(ASH), SHOWS_AT * Q, SHOWS_AT * Q)


def rules(*, chip: bool = True) -> Rules:
    """`chip`: leave the chip's effect out (the control: the same chip shown, lowering nothing)."""
    quarry = CardDef(QUARRY, QUARRY_S, outcome=Outcome(stores=(Amount(STONE, QUARRY_MAKES * Q),)))
    hang = CardDef(HANG, 600, inputs=(Amount(WRAPS, 2 * Q),), drains=(Amount(ASH, SHOWS_AT * Q),))
    halved = Modifier(RateRef(QUARRY, FlowKind.MAKE, STONE), ModifierKind.MUL_BP, HALVED_BP, SourceId(str(CHOKED)))
    first = Outcome(unlocks=(Unlock(UnlockKind.CHIP, str(CHOKED)), Unlock(UnlockKind.CARD, str(HANG))))
    return Rules(
        (StoreDef(LEFT, 130 * Q, 130 * Q), StoreDef(ASH, 24 * Q, 0), StoreDef(STONE, 10**6 * Q, 0),
         StoreDef(WRAPS, 130 * Q, 130 * Q)), (),
        (StandingDef(VENT, costs=(Flow(LEFT, RATE_SCALE),), makes=(Flow(ASH, RATE_SCALE // 2),)),),
        PacingCurve((10**15,)), cards=(quarry, hang),
        chips=(ChipDef(CHOKED, WHEN, effects=(halved,) if chip else ()),),
        triggers=(TriggerDef(TriggerId("first_ash"), WHEN, first),),
        opening=(*(Unlock(UnlockKind.STORE, str(s)) for s in (LEFT, ASH, STONE, WRAPS)), Unlock(UnlockKind.ACTION, str(VENT)),
                 Unlock(UnlockKind.CARD, str(QUARRY))))
