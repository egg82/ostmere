"""Who a hurt keeps off their feet, and off named work after that (EN45). The days are dawns, as `days:` counts them. They pass while
nobody looks in, but whoever is in bed gets up at a visit. A rate says which it is by `hurt` (409), and what ends with its days by
`clears` (410)."""
from collections.abc import Set
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Sets, SetTo
from ...design.conditions import Fact
from ...design.effects import CardTarget, Do, Effect, PersonTarget, StateTarget
from ...design.parts.kept import Laid
from ...design.ids import PLAYER, PersonId, StateId
from ...engine.core.ids import CardId
from ..plan import NIGHTFALL
from ..state import Economy, Hurt
from ..stores import Town, acts

DAY = 24 * 3600
DAYS = {"days": 1, "weeks": 7}
DOWN = tuple(StateId(name) for name in (
    "laid_up", "frost_3_down", "frost_4_down", "frost_5_down", "clawed_down", "guard_hurt", "crack_down", "house_hurt"))
"""The states that name somebody off their feet while their own `_is` still says town. The rest of EN106's keep people off walks alone."""


def hurt_now(town: Town) -> Economy:
    """At any instant, each hurt once, as its condition comes to hold."""
    rates = [e for e in town.plan.catalogue.hurts if e.id not in town.economy.spent and acts(town, e)]
    economy = town.economy
    for rate in sorted(rates, key=lambda e: (e.hurt is Laid.WORK, e.op is Do.ADD)):
        who = _who(town, rate)
        if who is None:
            continue
        last = next((h for h in economy.hurts if h.person == who), None)
        if last and last.clears and _over(last, economy.time):
            continue
        dawn = economy.dusk + NIGHTFALL - DAY
        now = last or Hurt(who, rate.id, economy.time, dawn, dawn)
        assert isinstance(rate.amount, Fraction)
        assert rate.unit is not None
        days = int(rate.amount * DAYS[rate.unit] * DAY)
        if rate.hurt is Laid.WORK:
            new = replace(now, work=rate.id, work_until=max(now.work_until, now.bed_until + days), up=now.up or last is None,
                          clears=(*now.clears, rate.clears) if rate.clears else now.clears)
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


def mended(economy: Economy) -> tuple[Economy, tuple[Sets, ...]]:
    """A hurt whose days are over goes, and what it `clears` is for the story to put."""
    over = tuple(h for h in economy.hurts if h.clears and _over(h, economy.time))
    sets = tuple({state: SetTo(None)} for h in over for state in h.clears)
    return replace(economy, hurts=tuple(h for h in economy.hurts if h not in over)), sets


def in_bed(town: Town) -> Set[PersonId]:
    named = {town.facts.value((Fact.STATE, state)) for state in DOWN if state in town.plan.catalogue.states}
    return {h.person for h in town.economy.hurts if not h.up} | {PersonId(p) for p in named if isinstance(p, str) and p in town.plan.catalogue.people}


def off_work(town: Town, person: PersonId) -> Set[CardId]:
    """The cards that a hurt keeps somebody from once they are up."""
    causes = [h.work for h in town.economy.hurts if h.person == person and h.work]
    return {card for cause in causes for card in _kept_off(town.plan.catalogue.effects[cause])}


def _unhealed(economy: Economy, hurts: tuple[Hurt, ...]) -> tuple[Hurt, ...]:
    """One that `clears` something stays until `mended` has handed that on."""
    return tuple(h for h in hurts if h.clears or not _over(h, economy.time))


def _over(hurt: Hurt, now: int) -> bool:
    return hurt.up and hurt.work_until <= now


def _kept_off(rate: Effect) -> frozenset[CardId]:
    return frozenset(t.card for t in rate.within if isinstance(t, CardTarget))


def _who(town: Town, rate: Effect) -> PersonId | None:
    for target in rate.reaches:
        name = target.person if isinstance(target, PersonTarget) else town.facts.value((Fact.STATE, target.state)) if isinstance(target, StateTarget) else None
        if isinstance(name, str) and (name == PLAYER or name in town.plan.catalogue.people):
            return PersonId(name)
    return None
