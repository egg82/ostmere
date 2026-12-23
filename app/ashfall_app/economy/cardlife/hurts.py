"""Who a hurt keeps off their feet, and off named work after that (EN45). The days are dawns, as `days:` counts them. They pass while
nobody looks in, but whoever is in bed gets up at a visit."""
from collections.abc import Set
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.effects import CardTarget, Do, Effect, PersonTarget, StateTarget
from ...design.ids import PLAYER, EffectId, PersonId, StateId
from ...engine.core.ids import CardId
from ..plan import NIGHTFALL
from ..state import Economy, Hurt
from ..stores import Town, acts

DAY = 24 * 3600
HURTS = tuple(EffectId(name) for name in (
    "iii-1/r_john_hands", "iii-1/r_john_broth", "iii-1/r_john_alone", "iii-1/r_john_worse", "iii-1/r_john_weeks", "iii-1/r_davy_down",
    "iii-1/r_davy_after", "iii-1/r_oliver_down", "iii-1/r_oliver_after", "iii-1/r_baldwin_down", "iii-1/r_baldwin_after",
    "iv-2/r_ladder_days", "iv-5/r_lying_in", "iv-5/r_lying_in_hard", "v-6/r_hurt_near", "v-6/r_hurt_far", "v-6/r_hurt_house"))
"""The rates that lay somebody up and that no scene ends. One `within` some cards keeps them off those once they are up. No field in the
sheets tells them from other days that a person has, such as how long somebody means to be gone."""
DOWN = tuple(StateId(name) for name in (
    "laid_up", "frost_3_down", "frost_4_down", "frost_5_down", "clawed_down", "guard_hurt", "crack_down", "house_hurt"))
"""The states that name somebody off their feet while their own `_is` still says town. The rest of EN106's keep people off walks alone."""


def hurt_now(town: Town) -> Economy:
    """At any instant, each hurt once, as its condition comes to hold."""
    rates = [e for i in HURTS if (e := town.plan.catalogue.effects.get(i)) and i not in town.economy.spent and acts(town, e)]
    economy = town.economy
    for rate in sorted(rates, key=lambda e: (bool(_work(e)), e.op is Do.ADD)):
        who = _who(town, rate)
        if who is None:
            continue
        last = next((h for h in economy.hurts if h.person == who), None)
        dawn = economy.dusk + NIGHTFALL - DAY
        now = last or Hurt(who, rate.id, economy.time, dawn, dawn)
        assert isinstance(rate.amount, Fraction)
        days = int(rate.amount * DAY)
        if _work(rate):
            new = replace(now, work=rate.id, work_until=max(now.work_until, now.bed_until + days), up=now.up or last is None)
        else:
            bed = max(now.bed_until, dawn) + days if rate.op is Do.ADD else max(now.bed_until, dawn + days)
            new = replace(now, bed_until=bed, work_until=max(bed, now.work_until + bed - now.bed_until), up=False)
        economy = replace(economy, hurts=(*(h for h in economy.hurts if h != last), new), spent={**economy.spent, rate.id: 1})
    return economy


def up_again(economy: Economy) -> Economy:
    """At a visit, whoever has been in bed for all their days."""
    return replace(economy, hurts=_unhealed(economy, tuple(replace(h, up=h.up or h.bed_until <= economy.time) for h in economy.hurts)))


def healed(economy: Economy) -> Economy:
    """At a dawn, whoever is up and has had all their days off some work."""
    return replace(economy, hurts=_unhealed(economy, economy.hurts))


def in_bed(town: Town) -> Set[PersonId]:
    named = {town.facts.value((Fact.STATE, state)) for state in DOWN if state in town.plan.catalogue.states}
    return {h.person for h in town.economy.hurts if not h.up} | {PersonId(p) for p in named if isinstance(p, str) and p in town.plan.catalogue.people}


def off_work(town: Town, person: PersonId) -> Set[CardId]:
    """The cards that a hurt keeps somebody from once they are up."""
    causes = [h.work for h in town.economy.hurts if h.person == person and h.work]
    return {card for cause in causes for card in _work(town.plan.catalogue.effects[cause])}


def _unhealed(economy: Economy, hurts: tuple[Hurt, ...]) -> tuple[Hurt, ...]:
    return tuple(h for h in hurts if not h.up or h.work_until > economy.time)


def _work(rate: Effect) -> frozenset[CardId]:
    return frozenset(t.card for t in rate.within if isinstance(t, CardTarget))


def _who(town: Town, rate: Effect) -> PersonId | None:
    for target in rate.reaches:
        name = target.person if isinstance(target, PersonTarget) else town.facts.value((Fact.STATE, target.state)) if isinstance(target, StateTarget) else None
        if isinstance(name, str) and (name == PLAYER or name in town.plan.catalogue.people):
            return PersonId(name)
    return None
