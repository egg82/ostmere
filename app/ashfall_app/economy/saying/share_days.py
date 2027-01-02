"""How long a job that runs at a share of the player's day has left (1263)."""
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
    pace = faster(card, now.facts, now.economy.skills, now.plan.catalogue.effects, now.plan.paced)
    hands = town.at.table.hands.get(card.id) or share * hour_on(now, card.id)
    if not hands:
        raise NoNumber(f"no hands for {card.id}")
    return Fraction(max(1, math.ceil(left / (hands * pace * A_DAY * HOUR * RATE_SCALE))))
