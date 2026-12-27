"""What keeps an entry of the queue from starting now. One that can't is passed over and keeps its place (mixes.controlling)."""

from ...design.cards import ByParty, Card
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId, StoreId
from ..cardlife.parties import busy_with, needs_player
from ..cards import WAITS, Wait, is_open, state_of, waits
from ..food import is_food
from ..loads.laying import stands
from ..loads.lying import by_load
from ..settling.free import kept_from, lacks
from ..stages import between, own_days, runs_by_tap, takes_hands, under_way
from ..state import Queued, QueuedMix, QueuedRun
from ..stores import Town
from .by_share import lent
from .line_runs import can_begin, has_hands
from .mixes import retired_in
from ..placing.on_crew import in_town

HANDS = frozenset((Wait.TAP, Wait.DAY))
"""The queue taps it, and comes to it when the hands are free. Whether a card needs a tap follows from what runs, which asks this."""


def cant_start(town: Town, entry: Queued) -> bool:
    """Something else than the hands holds it back now, what stands above it too (SC23). A mix starts unless it has stopped (SC43), and one under way is no longer
    held back, but by a later stretch's card that has closed."""
    if isinstance(entry, QueuedMix):
        return bool(retired_in(town, entry.mix))
    if isinstance(entry, QueuedRun):
        return not has_hands(town.economy, entry.card) and (not can_begin(town, entry.card) or bool(kept_from(town, entry)))
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if by_load(card):
        return not stands(town, card) or bool(kept_from(town, entry))
    if under_way(state) and (card.stretch == OPENING or is_open(town, card)):
        return False
    return not is_open(town, card) or any(holds(town, card) for why, holds in WAITS if why not in HANDS) or bool(kept_from(town, entry))


def fed_lacks(town: Town) -> dict[tuple[CardId, StoreId], int]:
    """What a party that has yet to leave still lacks in the stores, food and all. The piles hold the price alone."""
    out: dict[tuple[CardId, StoreId], int] = {}
    for ident, effects in town.plan.with_card.items():
        if ident in town.at_hand and (card := town.plan.catalogue.cards.get(ident)) and isinstance(card.doer, ByParty):
            state = state_of(town.economy, ident)
            if state.trip is None and between(state, card) and any(is_food(card, e) for e in effects) and is_open(town, card):
                out |= {(ident, store): left for store, left in lacks(town, card).items()}
    return out


def tappable(town: Town, card: Card) -> bool:
    return waits(town, card) == (Wait.TAP,) or lent(town, card) and (card.stretch == OPENING or is_open(town, card))


def away(town: Town, card: Card) -> bool:
    """Nothing of a later stretch is begun or paid for by an entry or a rule while the player is out: a tap isn't taken then either."""
    return card.stretch != OPENING and not card.passes and PLAYER not in in_town(town)


def needs_home(town: Town, card: Card) -> bool:
    """The player's hands, their tap or their place in a party, while they are out: the job they are out on isn't one (SC86)."""
    if not away(town, card) or busy_with(town.economy, town.plan.catalogue, PLAYER) == card.id:
        return False
    if isinstance(card.doer, ByParty):
        return needs_player(town, card)
    return runs_by_tap(card) or takes_hands(card, town.facts) or bool(own_days(card, town.facts))
