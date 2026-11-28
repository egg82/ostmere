"""A fixture chore whose chip raises a standing's draw (week-six-plan item 2), as the engine sees it: a standing piles up
rime an item an hour from 0; an outpost's upkeep standing draws the post's store an item an hour; a chip shows at 12
rime and raises the upkeep's draw by half while it shows; the trigger at its first showing opens its cure, a hands card
that takes a spare store and drains the rime. Never a shipped chapter (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, RATE_SCALE, ActionId, Amount, AtLeast, CardDef, CardId, ChipDef, ChipId, Flow, FlowKind,
    Modifier, ModifierKind, Outcome, PacingCurve, RateRef, Rules, SourceId, StandingDef, StoreDef, StoreId, StoreValue,
    TriggerDef, TriggerId, Unlock, UnlockKind,
)

HOUR = 3600
RIME, POST, KEPT, SPARE = StoreId("rime"), StoreId("post"), StoreId("kept"), StoreId("spare")
FROST, UPKEEP = ActionId("frost"), ActionId("upkeep")
BANK = CardId("bank")
RIMED = ChipId("rimed")
SHOWS_AT, POST_HELD, RAISED_BP = 12, 60, 15000
"""The chip shows at 12 rime, 12 hours from the start; the post's store starts full at 60; the chip draws +50%."""
WHEN = AtLeast(StoreValue(RIME), SHOWS_AT * Q, SHOWS_AT * Q)


def rules(*, chip: bool = True) -> Rules:
    """`chip`: leave the chip's effect out (the control: the same chip shown, raising nothing)."""
    bank = CardDef(BANK, 600, inputs=(Amount(SPARE, 4 * Q),), drains=(Amount(RIME, SHOWS_AT * Q),))
    raised = Modifier(RateRef(UPKEEP, FlowKind.COST, POST), ModifierKind.MUL_BP, RAISED_BP, SourceId(str(RIMED)))
    first = Outcome(unlocks=(Unlock(UnlockKind.CHIP, str(RIMED)), Unlock(UnlockKind.CARD, str(BANK))))
    return Rules(
        (StoreDef(RIME, 24 * Q, 0), StoreDef(POST, POST_HELD * Q, POST_HELD * Q), StoreDef(KEPT, 10**6 * Q, 0),
         StoreDef(SPARE, 72 * Q, 72 * Q)), (),
        (StandingDef(FROST, makes=(Flow(RIME, RATE_SCALE),)),
         StandingDef(UPKEEP, costs=(Flow(POST, RATE_SCALE),), makes=(Flow(KEPT, RATE_SCALE),))),
        PacingCurve((10**15,)), cards=(bank,),
        chips=(ChipDef(RIMED, WHEN, effects=(raised,) if chip else ()),),
        triggers=(TriggerDef(TriggerId("first_rime"), WHEN, first),),
        opening=(*(Unlock(UnlockKind.STORE, str(s)) for s in (RIME, POST, KEPT, SPARE)),
                 *(Unlock(UnlockKind.ACTION, str(a)) for a in (FROST, UPKEEP))))
