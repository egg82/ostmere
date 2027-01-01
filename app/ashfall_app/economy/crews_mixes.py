"""Another's job in a mix: a job of a crew that the day's owner isn't in, or one that names another person. No day but that crew's or
person's own names a mix that holds it, straight or through another mix. Which jobs are a crew's is what hands/people.py says of
them now, and which are a person's what cardlife/theirs.py does. One that is over is nobody's, and keeps its place in the mix."""
from collections.abc import Callable, Iterable
from dataclasses import replace

from ..design.cards import ByParty
from ..design.catalogue import Catalogue
from ..design.ids import PLAYER, CrewId, PersonId
from ..engine.core.ids import CardId, MixId
from .cardlife.theirs import named_alone
from .hands.people import anothers, crews_now, jobs_of_crews, one_named
from .orders import MixRun, MixSaved, QueueSet, RulesSet, ordered
from .shares import shared_over
from .state import CardShare, Day, Economy, Mix, MixRule, QueuedMix, TapRule
from .steps import Change
from .stores import Town
from .mixes.inside import inside
from .needs.rules_over import job_over

type Who = PersonId | CrewId


def doubtful(catalogue: Catalogue, economy: Economy) -> bool:
    """Some mix or somebody's rule holds a job that names a crew. Without one there is nothing to ask the town, whose answer costs."""
    ruled = (card for _, card in _ruled(economy))
    return any(_names_a_crew(catalogue, card) for card in (*(part.card for mix in economy.mixes for part in mix.parts if isinstance(part, CardShare)), *ruled))


def lends(town: Town, change: Change) -> bool:
    """The change would name such a mix on a day that doesn't name it now."""
    if not isinstance(change, MixSaved | MixRun | RulesSet | QueueSet):
        return False
    after = ordered(town, change)
    if not doubtful(town.plan.catalogue, after):
        return False
    barred = _barred(town)
    return bool(_breaches(after, barred) - _breaches(town.economy, barred))


def _breaches(economy: Economy, barred: Callable[[Who], frozenset[CardId]]) -> set[tuple[Who, CardId]]:
    mixes = {m.id: m.parts for m in economy.mixes}
    queued = [(PLAYER, entry.mix) for entry in economy.orders.queue if isinstance(entry, QueuedMix)]
    named = [(who, mix) for who, day in economy.days.items() for mix in _named(day)] + queued
    return {(who, part.card) for who, name in named for held in inside(mixes, [name]) for part in mixes[held]
            if isinstance(part, CardShare) and part.card in barred(who)} | {(who, card) for who, card in _ruled(economy) if card in barred(who)}


def kept_out(town: Town) -> Callable[[Who], frozenset[CardId]]:
    """The jobs in the saved mixes for which `lends` refuses a mix on this day: not one that the day names already."""
    if not doubtful(town.plan.catalogue, town.economy):
        return lambda who: frozenset()
    barred, mixed = _barred(town), frozenset(part.card for mix in town.economy.mixes for part in mix.parts if isinstance(part, CardShare))
    has = _breaches(town.economy, barred)
    return lambda who: frozenset(card for card in mixed & barred(who) if (who, card) not in has)


def mended(town: Town) -> Economy:
    """Each mix that no crew's own day names, without the jobs of the crews that the player isn't in."""
    economy, theirs = town.economy, _not_over(town, anothers(town))
    mixes = {m.id: m.parts for m in economy.mixes}
    crews = {crew.crew for crew in town.plan.catalogue.crews}
    held = inside(mixes, (name for who, day in economy.days.items() if who in crews for name in _named(day)))
    return replace(economy, mixes=tuple(m if m.id in held else _without(m, theirs) for m in economy.mixes))


def _names_a_crew(catalogue: Catalogue, name: CardId) -> bool:
    card = catalogue.cards.get(name)
    return card is not None and not isinstance(card.doer, ByParty) and card.doer.crew is not None


def _barred(town: Town) -> Callable[[Who], frozenset[CardId]]:
    by, players = jobs_of_crews(town)
    jobs = _not_over(town, frozenset[CardId]().union(*by.values()))
    named, sole = named_alone(town), one_named(town)
    alone = _not_over(town, named)

    def barred(who: Who) -> frozenset[CardId]:
        person = sole.get(CrewId(who), who)
        others = frozenset(card for card in alone if person not in named[card])
        if who == PLAYER:
            return jobs - players | others
        own = [who] if who in by else [crew for crew, people in crews_now(town).items() if who in people]
        return jobs - frozenset[CardId]().union(*(by.get(CrewId(crew), frozenset()) for crew in own)) | others

    return barred


def _not_over(town: Town, jobs: Iterable[CardId]) -> frozenset[CardId]:
    return frozenset(card for card in jobs if not job_over(town, town.plan.catalogue.cards[card]))


def _ruled(economy: Economy) -> list[tuple[Who, CardId]]:
    """The jobs that rules run by themselves, but for the player's, which are taps."""
    return [(who, rule.card) for who, day in economy.days.items() if who != PLAYER for rule in day.rules if isinstance(rule, TapRule)]


def _named(day: Day) -> Iterable[MixId]:
    rules = [rule.mix for rule in day.rules if isinstance(rule, MixRule)]
    return rules if day.active is None else [day.active, *rules]


def _without(mix: Mix, jobs: frozenset[CardId]) -> Mix:
    rest = [part for part in mix.parts if not (isinstance(part, CardShare) and part.card in jobs)]
    if len(rest) == len(mix.parts):
        return mix
    given = shared_over([part.share_bp for part in rest], sum(part.share_bp for part in mix.parts))
    return replace(mix, parts=tuple(replace(part, share_bp=share) for part, share in zip(rest, given, strict=True)))
