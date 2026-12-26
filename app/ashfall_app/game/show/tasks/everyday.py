"""The everyday jobs, which stay on the work page after the opening as one block (SC24)."""
from dataclasses import replace

from ....design.cards import ByCrew, Card
from ....design.catalogue import Catalogue
from ....design.effects import Per, PersonTarget
from ....design.ids import PLAYER
from ....economy.cards import state_of
from ....economy.changes import show
from ....economy.stages import goes_on, mixable
from ....engine.core.ids import CardId
from ...known import Seam
from ...save import Save
from ..desk import TOWN, Desk, desk


def everyday(d: Desk) -> tuple[CardId, ...]:
    """The block, in its order: by when each was first shown, those shown together as the sheets have them, and one that nothing has
    shown yet after all that were. None in the opening."""
    if d.first_day:
        return ()
    there = [card for card in d.cards if of_every_day(card) and (_alone(card) or mixable(state_of(d.save.economy, card.id), card))]
    shown = {card.id: state_of(d.save.economy, card.id).first_shown for card in there}
    return tuple(sorted(shown, key=lambda card: (shown[card] is None, shown[card] or 0)))


def of_every_day(card: Card) -> bool:
    """One in the town with no last time that is anybody's or the player's by name, has no setting, and pays nothing per time or per thing."""
    if card.place != TOWN or not goes_on(card) or card.on_tasks or card.hours_out is not None or not isinstance(card.doer, ByCrew):
        return False
    return card.doer.crew in (None, PersonTarget(PLAYER)) and not card.settings and not any(e.per in (Per.ONCE, Per.EACH) for e, _ in card.pays)


def _alone(card: Card) -> bool:
    """It works by itself, so no mix takes it."""
    return card.standing is not None and bool(card.standing.by_itself)


def jobs_shown(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """With when each job of the block was first on the page, which its order goes by."""
    return replace(save, economy=show(save.economy, everyday(desk(save, catalogue, seam))))
