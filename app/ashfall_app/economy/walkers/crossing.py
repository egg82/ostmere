"""How long a card's walk takes with the rates on its time: its own seconds, and the crossing's."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.cards import Card
from ...design.effects import CardTarget, Do, Effect, Event, Flow, Measured, Per, StateTarget
from ..stores import Town, acts, number_of

HOUR = 3600
SECONDS = {"hours": HOUR, None: 24 * HOUR, "days": 24 * HOUR, "nights": 24 * HOUR}
"""What a rate on a walk's time counts in. One with no unit is in days (format.md, "Rates")."""
BOTH_WAYS: Mapping[Event, int] = {Event("game:crossing_one_way"): 2}
"""What happens so many times on one crossing, over the flats and back."""


def with_rates(town: Town, card: Card, seconds: int) -> int:
    return int(sum(hours_of(town, card, seconds)))


def hours_of(town: Town, card: Card, seconds: int) -> tuple[Fraction, Fraction]:
    """Seconds of its own and of the crossing. A rate that sets the time stands in for the base, those that add to it come on top,
    and then those that multiply it."""
    crossing, own = Fraction(0), Fraction(seconds)
    acting = [e for e in town.plan.on_time if _reaches(card, e) and acts(town, e)]
    for effect in sorted(acting, key=lambda e: (Do.SET, Do.ADD, Do.TAKE, Do.TIMES, Do.DIVIDE).index(e.op)):
        assert isinstance(effect.amount, Fraction)
        if effect.op is Do.TIMES or effect.op is Do.DIVIDE:
            own = own * effect.amount if effect.op is Do.TIMES else own / effect.amount
            continue
        by = effect.amount * SECONDS[effect.unit] * _times(town, effect)
        if Flow.CROSSING in effect.reaches:
            crossing += -by if effect.op is Do.TAKE else by
        else:
            own = by if effect.op is Do.SET else own - by if effect.op is Do.TAKE else own + by
    return max(Fraction(0), own), max(Fraction(0), crossing)


def _reaches(card: Card, effect: Effect) -> bool:
    at = CardTarget(card.id)
    if effect.meant is not None or effect.unit not in SECONDS or effect.within and any(isinstance(w, CardTarget) for w in effect.within) and at not in effect.within:
        return False
    counted = [t for t in effect.each if isinstance(t, CardTarget)]
    if effect.per not in (Per.EACH, Per.STANDING) or counted and at not in counted:
        return False
    if any(isinstance(t, Event) and t not in BOTH_WAYS or isinstance(t, Measured) for t in effect.each):
        return False
    return at in effect.reaches or card.crosses and Flow.CROSSING in effect.reaches


def _times(town: Town, effect: Effect) -> Fraction:
    """Once for the trip, or once for each of what a state counts."""
    if any(isinstance(t, StateTarget) for t in effect.each):
        return number_of(town, effect.each)
    return Fraction(max((BOTH_WAYS[t] for t in effect.each if isinstance(t, Event)), default=1))
