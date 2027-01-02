"""How long a job that runs at a share of the player's day has left (1263), and takes at the whole of it (1270)."""
import math
from fractions import Fraction

from ...design.cards import Card
from ...design.ids import PLAYER
from ...design.saying.sums import NoNumber
from ...engine.core.units import RATE_SCALE
from ..cards import left_out, state_of, work_of
from ..hands.by_share import share_set
from ..hands.hours import A_DAY
from ..placing.could import hour_on
from ..skills.tops import faster
from .asked import HOUR, TownAsked


def share_days(town: TownAsked, card: Card) -> Fraction:
    """Whole days of all its stages, the last one begun counted, by the hands that are on it, else by the share that is set. Raises NoNumber
    where there is none, or the player can't be at it."""
    now = town.at.town
    state, share = state_of(now.economy, card.id), share_set(now, card.id)
    if not card.at_share or card.stages is None or not share or left_out(now, card, (PLAYER,)):
        raise NoNumber(f"{card.id} has no share")
    done = state.work.start_value if state.work else state.given
    left = (card.stages - state.stage) * work_of(now, card) - done
    hands = town.at.table.hands.get(card.id) or share * hour_on(now, card.id)
    return Fraction(max(1, math.ceil(_days(town, card, left, hands))))


def full_days(town: TownAsked, card: Card) -> Fraction:
    """Days of all its stages at the whole of the player's day, not yet whole: the sum adds the way there and back first. Said before
    the player has gone, so it doesn't ask whether they can be at it."""
    now = town.at.town
    if card.stages is None:
        raise NoNumber(f"{card.id} has no stages")
    return _days(town, card, card.stages * work_of(now, card), hour_on(now, card.id))


def _days(town: TownAsked, card: Card, work: int, hands: Fraction) -> Fraction:
    now = town.at.town
    pace = faster(card, now.facts, now.economy.skills, now.plan.catalogue.effects, now.plan.paced)
    if not hands:
        raise NoNumber(f"no hands for {card.id}")
    return work / (hands * pace * A_DAY * HOUR * RATE_SCALE)
