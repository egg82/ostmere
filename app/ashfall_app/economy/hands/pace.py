"""How much of an hour's work somebody does in an hour: the player's own pace, and what is on a person's day. A tap
keeps the pace it began at to its end, and a mix goes by the needs that are felt now (main's design/core/core.txt: "A tap on HANDS runs
at the speed it had at its start")."""
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.effects import Do, Effect, PersonTarget, StateTarget
from ...design.ids import PLAYER, PersonId
from ..cardlife.hurts import in_bed
from ..needs.felt import pace, slowing
from ..needs.town import at_pace, slower
from ..state import Day, Economy
from ..shares import NONE
from ..stores import Town, acts
from .hours import A_DAY
from .mixes import runs


def player_pace(town: Town) -> Fraction:
    needs, day = town.plan.catalogue.needs, town.economy.days.get(PLAYER, Day(None))
    slowed = day.slowed
    kept = slowed is not None and runs(town, PLAYER).card == slowed[0]
    by = at_pace(Fraction(day.slower, 1000) if kept else slower(town))
    return by * pace(needs, town.facts, slowed[1] if slowed and kept else slowing(needs, town.facts))


def paced(town: Town) -> Economy:
    """What slows a tap is fixed as it begins, and forgotten as the hands leave it."""
    day = town.economy.days.get(PLAYER, Day(None))
    if day.tap == (day.slowed[0] if day.slowed else None):
        return town.economy
    slowed = None if day.tap is None else (day.tap, slowing(town.plan.catalogue.needs, town.facts))
    return replace(town.economy, days={**town.economy.days, PLAYER: replace(day, slowed=slowed, slower=0 if slowed is None else int(slower(town) * 1000))})


def fit(town: Town, who: PersonId) -> Fraction:
    """The hand-hours an hour somebody is good for. Item S5 lowers it for the sick."""
    return NONE if who in in_bed(town) else (player_pace(town) if who == PLAYER else at_pace(slower(town))) * _to_have(town, who)


def _to_have(town: Town, who: PersonId) -> Fraction:
    """Their day beside everybody's, by the rates on it: the last that sets it, and what others add."""
    day, more = Fraction(A_DAY), NONE
    for effect in town.plan.day_changes:
        if acts(town, effect) and who in _named(town, effect):
            assert isinstance(effect.amount, Fraction)
            day, more = (effect.amount, more) if effect.op is Do.SET else (day, more + effect.amount)
    return max(NONE, day + more) / A_DAY


def _named(town: Town, effect: Effect) -> tuple[object, ...]:
    """Those its scope names, and with none there those it reaches."""
    scope = tuple(t.person for t in effect.within if isinstance(t, PersonTarget))
    return scope or tuple(t.person if isinstance(t, PersonTarget) else town.facts.value((Fact.STATE, t.state))
                          for t in effect.reaches if isinstance(t, PersonTarget | StateTarget))
