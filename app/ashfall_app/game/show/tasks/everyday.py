"""The everyday jobs, which stay on the work page after the opening as one block (SC24)."""
from dataclasses import replace

from ....design.cards import Card
from ....design.catalogue import Catalogue
from ....economy.cards import state_of
from ....economy.changes import show
from ....economy.hands.mixes import places_taken
from ....economy.stages import mixable, of_every_day as of_every_day
from ....engine.core.ids import CardId
from ...known import Seam
from ...save import Save
from ..desk import Desk, desk


def everyday(d: Desk) -> tuple[CardId, ...]:
    """The block, in its order: by when each was first shown, those shown together as the sheets have them, and one that nothing has
    shown yet after all that were. One that took another's place goes by the first of them all (SC24). None in the opening."""
    if d.first_day:
        return ()
    there = [card for card in d.cards if of_every_day(card) and (_alone(card) or mixable(state_of(d.save.economy, card.id), card))]
    taken, sheets = places_taken(d.at.town), {card: n for n, card in enumerate(d.catalogue.cards)}

    def place(card: CardId) -> tuple[bool, int, int]:
        had = ((state_of(d.save.economy, c).first_shown, sheets[c]) for c in (card, *taken.get(card, ())))
        return min((when is None, when or 0, n) for when, n in had)

    return tuple(sorted((card.id for card in there), key=place))


def _alone(card: Card) -> bool:
    """It works by itself, so no mix takes it."""
    return card.standing is not None and bool(card.standing.by_itself)


def jobs_shown(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """With when each job of the block was first on the page, which its order goes by."""
    return replace(save, economy=show(save.economy, everyday(desk(save, catalogue, seam))))
