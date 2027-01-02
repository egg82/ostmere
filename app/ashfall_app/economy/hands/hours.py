"""Which rates and costs are hours of somebody's day: those held every day, those owed as something happens, and what a pay waits on."""
from collections.abc import Iterable, Mapping, Set
from fractions import Fraction

from ...design.effects import COMES_TO_HOLD, CardTarget, CrewTarget, Do, Effect, Flow, Measured, On, PersonTarget, Per, StateTarget, StoreTarget
from ...design.ids import PLAYER, EffectId
from ...design.parts.after_load import load_card
from ...engine.core.ids import CardId, StoreId
from ..settling.counts import COUNTED

HAND_HOURS = StoreId("hand_hours")
A_DAY = 24
"""Hand-hours in everybody's day (format.md, "Rates")."""
SHARE_OF_LOST = "share_of_lost"
"""The unit of a rate that gives back a part of what the others take from somebody's pace."""
_IN_HOURS: Mapping[str | None, Fraction] = {"percent": Fraction(A_DAY, 100), "fraction": Fraction(A_DAY), "hand_hours": Fraction(1),
                                           "hours": Fraction(1), "days": Fraction(A_DAY), "people": Fraction(A_DAY),
                                           "people_days": Fraction(A_DAY), "evenings": Fraction(6)}


def _on_the_town(effect: Effect) -> bool:
    return all(t == StoreTarget(HAND_HOURS) or t is Flow.TOWN for t in effect.reaches)


def _on_somebody(effect: Effect) -> bool:
    return all(t is Flow.TOWN or isinstance(t, PersonTarget | CrewTarget | StateTarget) for t in effect.reaches)


def is_less(effect: Effect) -> bool:
    return isinstance(effect.amount, Fraction) and (effect.op is Do.TAKE and effect.amount >= 0 or effect.op is Do.ADD and effect.amount < 0)


def _known(effect: Effect) -> bool:
    return _in_hours(effect) and _plain(effect)


def _in_hours(effect: Effect) -> bool:
    """An amount on `hours` with no unit is hand-hours, whoever's they are."""
    return effect.unit in _IN_HOURS or effect.on is On.HOURS and effect.unit is None


def _plain(effect: Effect) -> bool:
    return bool(effect.reaches) and not isinstance(effect.amount, Measured) and not any(isinstance(t, CrewTarget | Measured) and t not in COUNTED for t in effect.each)


def _of_their_day(effect: Effect) -> bool:
    """Plain hand-hours of the day of people it names, for as long as its `when` holds."""
    return effect.on is On.HOURS and effect.unit in (None, HAND_HOURS) and _plain(effect) and all(isinstance(t, PersonTarget | StateTarget) for t in effect.reaches) \
        and (effect.per is Per.DAY or effect.per is Per.ONCE and effect.op is Do.SET)


def _of_a_crews_day(effect: Effect) -> bool:
    """Hand-hours a day of a crew's people's, where the rate says that is its unit."""
    return effect.on is On.HOURS and effect.unit == HAND_HOURS and effect.per is Per.DAY and _plain(effect) and all(isinstance(t, CrewTarget) for t in effect.reaches)


def _of_the_towns_week(effect: Effect) -> bool:
    """Days a week of the town's people, held evenly for as long as its `when` holds."""
    return effect.per is Per.WEEK and _known(effect) and _on_the_town(effect)


def changes_day(effect: Effect) -> bool:
    """It gives somebody more or fewer hours to have, or multiplies what they are given. One that only takes some of them is a claim
    (`held_daily`)."""
    return _of_their_day(effect) and effect.op in (Do.SET, Do.ADD, Do.TIMES) and not is_less(effect)


def held_daily(effect: Effect) -> bool:
    """A part of the day that is taken before any share. What gives somebody more or fewer hours to have is no claim (`changes_day`)."""
    if effect.on is On.HOURS:
        return is_less(effect) and (_of_their_day(effect) or _of_a_crews_day(effect) or _of_the_towns_week(effect) or load_card(effect) is not None)
    if effect.per is Per.EACH and effect.on is On.SHARE:
        return _takes(effect) and bool(effect.each) and all(isinstance(t, StateTarget) or t in COUNTED for t in effect.each)
    if effect.per is not Per.DAY or not _known(effect):
        return False
    if effect.on is On.SHARE:
        return is_less(effect) and _on_somebody(effect)
    return effect.on is On.NEED and effect.op in (Do.SET, Do.ADD, Do.TAKE) and _on_the_town(effect)


def _takes(effect: Effect) -> bool:
    return effect.on in (On.SHARE, On.HOURS) and _known(effect) and is_less(effect) and effect.reaches == (PersonTarget(PLAYER),)


def owed_each(effect: Effect) -> bool:
    """A part of the player's day for each time a card's people set out."""
    return takes_each(effect) and bool(effect.each) and all(isinstance(t, CardTarget) for t in effect.each)


def takes_each(effect: Effect) -> bool:
    return effect.per is Per.EACH and _takes(effect)


def owed_season(effect: Effect) -> bool:
    """A part of the player's day at the first dawn of a season that it holds at (484)."""
    return effect.per is Per.SEASON and _takes(effect)


def owed_once(effect: Effect, trips: Set[CardId]) -> bool:
    """A rate that asks for hours once, or takes hours or a part of the day once (487) of whomever it names, or else of the town, and no
    answer's cost. One within a card that is a trip is the hours that the trip takes already."""
    if cost_in_hours(effect):
        return not any(isinstance(t, CardTarget) and t.card in trips for t in effect.within)
    return effect.on is On.NEED and effect.per is Per.ONCE and effect.unit is None and effect.reaches == (StoreTarget(HAND_HOURS),)


def owed_anew(effect: Effect) -> bool:
    """Hours of whomever it names, each time its own `when` comes to hold (516)."""
    return effect.per is Per.EACH and effect.each == (COMES_TO_HOLD,) and _takes_of_somebody(effect)


def gives_back(effect: Effect) -> bool:
    """A part of what is lost of a pace comes back in one step, as its `when` first holds (fires.py), and stays."""
    return effect.on is On.SPEED and effect.op is Do.ADD and effect.per is Per.ONCE and effect.unit == SHARE_OF_LOST


def first_share(effect: Effect) -> bool:
    """What a card has of the player's day to start with, which they can move after."""
    return effect.on is On.SHARE and effect.op is Do.SET and effect.per is Per.ONCE and effect.unit == "percent" \
        and effect.reaches == (PersonTarget(PLAYER),) and len(effect.within) == 1 and isinstance(effect.within[0], CardTarget)


def cost_in_hours(effect: Effect) -> bool:
    return effect.per is Per.ONCE and _takes_of_somebody(effect)


def _takes_of_somebody(effect: Effect) -> bool:
    return effect.on in (On.SHARE, On.HOURS) and _known(effect) and is_less(effect) and _on_somebody(effect)


def hours(effect: Effect) -> Fraction:
    """As the hand-hours it takes, below none for one that spares some."""
    assert isinstance(effect.amount, Fraction)
    n = effect.amount * (_IN_HOURS[effect.unit] if effect.unit else 1)
    return n if effect.on is On.NEED and effect.op is not Do.TAKE else -n if effect.on is On.NEED else abs(n)


def hours_a_day(effect: Effect) -> Fraction:
    """Of one that is held out of every day (`held_daily`)."""
    return hours(effect) / (7 if effect.per is Per.WEEK else 1)


def by_awaited(effects: Iterable[Effect]) -> Mapping[EffectId, tuple[Effect, ...]]:
    """What pays some dawns after a rate's hours are worked off, by that rate."""
    out: dict[EffectId, tuple[Effect, ...]] = {}
    for effect in effects:
        if effect.after is not None and effect.after.rate is not None:
            out[effect.after.rate] = (*out.get(effect.after.rate, ()), effect)
    return out
