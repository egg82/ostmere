"""The everyday jobs, which stay on the work page after the opening as one block (SC24)."""
from ...design.cards import ByCrew, Card
from ...design.effects import PersonTarget
from ...design.ids import PLAYER
from ...economy.cards import state_of
from ...economy.stages import goes_on, mixable
from ...engine.core.ids import CardId
from .desk import TOWN, Desk


def everyday(d: Desk) -> frozenset[CardId]:
    """Those in the town with no last time that the player's own mix can hold, anybody's or the player's by name. They stand in the
    order of the view's cards, which is the catalogue's, as the opening's cards do. None in the opening."""
    if d.first_day:
        return frozenset()
    return frozenset(card.id for card in d.cards if card.place == TOWN and _by_hand_for_good(card) and mixable(state_of(d.save.economy, card.id), card))


def _by_hand_for_good(card: Card) -> bool:
    if not goes_on(card) or card.on_tasks or card.hours_out is not None or not isinstance(card.doer, ByCrew):
        return False
    return card.doer.crew in (None, PersonTarget(PLAYER)) and (card.standing is not None or any(case.value for case in card.work_hh))
