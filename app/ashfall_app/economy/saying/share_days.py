"""How long a job that runs at a share of the player's day has left (1263), the nights of that (1310), and what it takes at the whole of the day (1270)."""
import math
from fractions import Fraction

from ...design.cards import Card
from ...design.ids import PLAYER
from ...design.saying.sums import NoNumber
from ...engine.core.units import RATE_SCALE
from ..cards import left_out, state_of, work_of
from ..hands.by_share import player_shares, share_set
from ..hands.claims import after_claims
from ..hands.hours import A_DAY
from ..hands.pace import fit
from ..hands.people import folk_of
from ..placing.could import hour_on
from ..settling.spans import reaches
from ..shares import WHOLE
from ..skills.tops import faster
from ..stores import Town
from .asked import HOUR, TownAsked


def share_days(town: TownAsked, card: Card) -> Fraction:
    """Whole days of all its stages, the last one begun counted. Raises NoNumber as `_to_go` does."""
    left, hands = _to_go(town, card)
    return Fraction(max(1, math.ceil(_days(town, card, left, hands))))


def nights_till(town: TownAsked, card: Card) -> int:
    """Nightfalls after now and before all its stages are done. Raises NoNumber as `_to_go` does."""
    left, hands = _to_go(town, card)
    now, dusk = town.at.town.economy.time, town.at.town.economy.dusk
    ends = reaches(hands * _pace(town, card), now, left) if left else now
    if ends is None:
        raise NoNumber(f"no hands for {card.id}")
    return max(0, math.ceil(Fraction(ends - (dusk if dusk > now else dusk + A_DAY * HOUR), A_DAY * HOUR)))


def _to_go(town: TownAsked, card: Card) -> tuple[int, Fraction]:
    """The work of all its stages that is left, and the hands that are on it, else the share that is set. Raises NoNumber where there is no
    share, or the player can't be at it."""
    now = town.at.town
    state, share = state_of(now.economy, card.id), share_set(now, card.id)
    if not card.at_share or card.stages is None or not share or left_out(now, card, (PLAYER,)):
        raise NoNumber(f"{card.id} has no share")
    done = state.work.start_value if state.work else state.given
    left = (card.stages - state.stage) * work_of(now, card) - done
    return left, town.at.table.hands.get(card.id) or _once_on(now, card, share)


def _once_on(town: Town, card: Card, share: Fraction) -> Fraction:
    """The hands that its share gives a job that waits, as the table would: what the player owes comes first, and they are as quick as they are
    today. While that leaves none of the day, or they rest, as if it didn't."""
    folk = folk_of(town)
    mine = after_claims((player_shares(town),), folk.claims_of(PLAYER), True)[0].get(card.id)
    return (mine or share) * (fit(town, PLAYER) or WHOLE) * folk.quick(PLAYER, card)


def full_days(town: TownAsked, card: Card) -> Fraction:
    """Days of all its stages at the whole of the player's day, not yet whole: the sum adds the way there and back first. Said before
    the player has gone, so it doesn't ask whether they can be at it."""
    now = town.at.town
    if card.stages is None:
        raise NoNumber(f"{card.id} has no stages")
    return _days(town, card, card.stages * work_of(now, card), hour_on(now, card.id))


def _days(town: TownAsked, card: Card, work: int, hands: Fraction) -> Fraction:
    if not hands:
        raise NoNumber(f"no hands for {card.id}")
    return work / (hands * _pace(town, card) * A_DAY * HOUR * RATE_SCALE)


def _pace(town: TownAsked, card: Card) -> Fraction:
    now = town.at.town
    return faster(card, now.facts, now.economy.skills, now.plan.catalogue.effects, now.plan.paced)
