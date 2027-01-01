"""Who a hurt keeps off their feet, and off named work after that (EN45). The days are dawns, as `days:` counts them. They pass while
nobody looks in, but whoever is in bed gets up at a visit. A rate says which it is by `hurt` (409), and what ends with its days by
`clears` (410).

Whoever's own state says hurt, with no hurt that a rate counts, is in bed for a day and gets up at its hour with nobody looking in
(1064). A hurt of somebody whose state still says so stays in the list once they are up, so that no other is laid."""
from collections.abc import Set
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Sets, SetTo
from ...design.conditions import Fact
from ...design.effects import CardTarget, Do, Effect, PersonTarget, StateTarget
from ...design.parts.kept import Laid
from ...design.ids import PLAYER, EffectId, PersonId, StateId
from ...engine.core.ids import CardId
from ..plan import NIGHTFALL
from ..settling.by_facts import said_hurt
from ..settling.once import once
from ..state import Economy, Hurt
from ..stores import Town, acts

DAY = 24 * 3600
DAYS = {"days": 1, "weeks": 7}
BY_STATE = EffectId("state:hurt")
"""The `cause` of a hurt that no rate laid. A rate's hurt that puts them to bed takes its place."""
DOWN = tuple(StateId(name) for name in (
    "laid_up", "frost_3_down", "frost_4_down", "frost_5_down", "clawed_down", "guard_hurt", "crack_down", "house_hurt"))
"""The states that name somebody off their feet while their own `_is` still says town. The rest of EN106's keep people off walks alone."""


def hurt_now(town: Town) -> Economy:
    """At any instant, each hurt once, as its condition comes to hold."""
    rates = [e for e in town.plan.catalogue.hurts if e.id not in town.economy.spent and acts(town, e)]
    said = said_hurt(town.plan.catalogue, town.facts)
    economy = _laid(town.economy, said)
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
            if now.cause == BY_STATE:
                bed, now = dawn + days, replace(now, bed_until=dawn, work_until=max(dawn, now.work_until) if now.work else dawn)
            new = replace(now, cause=rate.id, bed_until=bed, work_until=max(bed, now.work_until + bed - now.bed_until), up=False)
        economy = replace(economy, hurts=(*(h for h in economy.hurts if h != last), new), spent={**economy.spent, rate.id: 1})
    hurts = tuple(now for hurt in economy.hurts if (now := _stands(hurt, said, economy.time)))
    return economy if hurts == economy.hurts else replace(economy, hurts=hurts)


def rising(economy: Economy) -> list[int]:
    """When those whom only their state put to bed get up."""
    return [h.bed_until for h in economy.hurts if h.cause == BY_STATE and not h.up and h.bed_until > economy.time]


def _laid(economy: Economy, said: tuple[PersonId, ...]) -> Economy:
    """A day in bed for each of `said` with no hurt, or with none but one that only keeps them off some work."""
    for who in said:
        last = next((h for h in economy.hurts if h.person == who), None)
        if last and not (last.up and last.cause == last.work):
            continue
        end = economy.time + DAY
        now = last or Hurt(who, BY_STATE, economy.time, end, end)
        new = replace(now, cause=BY_STATE, bed_until=end, work_until=max(end, now.work_until), up=False)
        economy = replace(economy, hurts=(*(h for h in economy.hurts if h != last), new))
    return economy


def _stands(hurt: Hurt, said: tuple[PersonId, ...], now: int) -> Hurt | None:
    """One that only a state laid gets up at its hour, and ends as the state stops saying hurt. Any other that is over goes then too."""
    if hurt.cause == BY_STATE:
        if hurt.person not in said:
            return replace(hurt, cause=hurt.work, bed_until=min(hurt.bed_until, now), up=True) if hurt.work else None
        return replace(hurt, up=True) if hurt.bed_until <= now and not hurt.up else hurt
    if _over(hurt, now) and not hurt.clears and hurt.person not in said:
        return None
    return replace(hurt, cause=hurt.work) if hurt.up and hurt.work and hurt.person not in said else hurt


def up_again(town: Town) -> Economy:
    """At a visit, whoever has been in bed for all their days."""
    economy = town.economy
    return replace(economy, hurts=_unhealed(town, tuple(replace(h, up=h.up or h.bed_until <= economy.time) for h in economy.hurts)))


def healed(town: Town) -> Economy:
    """At a dawn, whoever is up and has had all their days off some work."""
    return replace(town.economy, hurts=_unhealed(town, town.economy.hurts))


def mended(town: Town) -> tuple[Economy, tuple[Sets, ...]]:
    """A hurt whose days are over goes, and what it `clears` is for the story to put."""
    economy, said = town.economy, said_hurt(town.plan.catalogue, town.facts)
    over = tuple(h for h in economy.hurts if h.clears and _over(h, economy.time))
    sets = tuple({state: SetTo(None)} for h in over for state in h.clears)
    left = (replace(h, clears=()) if h in over else h for h in economy.hurts if h not in over or h.person in said)
    return replace(economy, hurts=tuple(left)), sets


@once
def in_bed(town: Town) -> Set[PersonId]:
    named = {town.facts.value((Fact.STATE, state)) for state in DOWN if state in town.plan.catalogue.states}
    return {h.person for h in town.economy.hurts if not h.up} | {PersonId(p) for p in named if isinstance(p, str) and p in town.plan.catalogue.people}


@once
def off_work(town: Town, person: PersonId) -> Set[CardId]:
    """The cards that a hurt keeps somebody from once they are up."""
    causes = [h.work for h in town.economy.hurts if h.person == person and h.work and not _over(h, town.economy.time)]
    return {card for cause in causes for card in _kept_off(town.plan.catalogue.effects[cause])}


def unhealed(economy: Economy) -> set[PersonId]:
    """Those with a hurt that still has days to run, or has yet to get them up."""
    return {h.person for h in economy.hurts if not _over(h, economy.time)}


def _unhealed(town: Town, hurts: tuple[Hurt, ...]) -> tuple[Hurt, ...]:
    """One that `clears` something stays until `mended` has handed that on."""
    said = said_hurt(town.plan.catalogue, town.facts)
    return tuple(h for h in hurts if h.clears or h.person in said or not _over(h, town.economy.time))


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
