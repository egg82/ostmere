"""A fixture chore whose chip lowers a card's make (week-seven-plan item 2), as the engine sees it: a beat's standing on a
finite pool piles up damp half an item an hour; a chip shows at 12 damp and lowers what the digging card makes by a quarter
while it shows; the trigger at its first showing opens its cure, a hands card that takes a store sitting at its cap and
drains the damp. Never a shipped chapter (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, RATE_SCALE, ActionId, Amount, AtLeast, CardDef, CardId, ChipDef, ChipId, Flow, FlowKind,
    Modifier, ModifierKind, Outcome, PacingCurve, RateRef, Rules, SourceId, StandingDef, StoreDef, StoreId, StoreValue,
    TriggerDef, TriggerId, Unlock, UnlockKind,
)

HOUR = 3600
LEFT, DAMP, ORE, WOOD = StoreId("left"), StoreId("damp"), StoreId("ore"), StoreId("wood")
SEEP = ActionId("seep")
DIG, FIRE = CardId("dig"), CardId("fire")
FOUL = ChipId("foul")
SHOWS_AT, DIG_MAKES, LOWERED_BP = 12, 4, 7500
"""The chip shows at 12 damp, 24 hours from the start; a dig makes 4 ore; the chip leaves three quarters of it."""
DIG_S = 1800
WHEN = AtLeast(StoreValue(DAMP), SHOWS_AT * Q, SHOWS_AT * Q)


def rules(*, chip: bool = True) -> Rules:
    """`chip`: leave the chip's effect out (the control: the same chip shown, lowering nothing)."""
    dig = CardDef(DIG, DIG_S, outcome=Outcome(stores=(Amount(ORE, DIG_MAKES * Q),)))
    fire = CardDef(FIRE, 600, inputs=(Amount(WOOD, 4 * Q),), drains=(Amount(DAMP, SHOWS_AT * Q),))
    lowered = Modifier(RateRef(DIG, FlowKind.MAKE, ORE), ModifierKind.MUL_BP, LOWERED_BP, SourceId(str(FOUL)))
    first = Outcome(unlocks=(Unlock(UnlockKind.CHIP, str(FOUL)), Unlock(UnlockKind.CARD, str(FIRE))))
    return Rules(
        (StoreDef(LEFT, 150 * Q, 150 * Q), StoreDef(DAMP, 24 * Q, 0), StoreDef(ORE, 10**6 * Q, 0),
         StoreDef(WOOD, 72 * Q, 72 * Q)), (),
        (StandingDef(SEEP, costs=(Flow(LEFT, RATE_SCALE),), makes=(Flow(DAMP, RATE_SCALE // 2),)),),
        PacingCurve((10**15,)), cards=(dig, fire),
        chips=(ChipDef(FOUL, WHEN, effects=(lowered,) if chip else ()),),
        triggers=(TriggerDef(TriggerId("first_damp"), WHEN, first),),
        opening=(*(Unlock(UnlockKind.STORE, str(s)) for s in (LEFT, DAMP, ORE, WOOD)), Unlock(UnlockKind.ACTION, str(SEEP)),
                 Unlock(UnlockKind.CARD, str(DIG))))
