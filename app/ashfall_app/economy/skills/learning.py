"""What the player's own hands teach them. An hour on a skill's card is an hour towards its next level, and is lost at the top (EN60).
A lesson is the one card that gives no level: its hours go to whoever it is for (EN61), and where that is the player they are saved, up
to one lesson's worth, and paid out as twice the pace from the next lift on, until they are used up (EN62). A head start is filled by
the hours that are lost at the top, up to its own size, and paid out the same way, once."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.effects import Effect, PersonTarget, StateTarget, Target
from ...design.conditions import Fact, Facts
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId, SkillId
from ...engine.core.segments import Segment
from ...engine.core.units import RATE_SCALE
from ..limits.levels import practice
from ..settling.spans import moved
from ..shares import NONE, WHOLE
from ..stages import by_level, under_way
from ..state import Economy, Learned, Trip
from ..stores import Town, acts
from .pupils import head_starts, pupil, sharper_of
from .tops import HOUR, NEW, is_second, lift_of, reach

A_LESSON = 12 * HOUR
"""The most hand-seconds that are saved (engine.md, section 13, 10)."""
type Hands = Mapping[CardId, Fraction]


@dataclass(frozen=True)
class SkillNow:
    """One skill, for the screen."""

    skill: SkillId
    level: int
    top: int
    work: int
    """Hand-seconds the player has put in, and `next` and `whole` are how many the next level and the top come at."""
    next: int | None
    whole: int
    pace: Fraction
    """Hand-hours an hour that it rises by now, the head start's among them. 0 at the top."""
    saved: int
    ahead: int


def skill_of(card: Card, facts: Facts) -> SkillId | None:
    return first(card.skill, facts.holds)


def _taught(town: Town, card: Card, trip: Trip | None) -> bool:
    """The lesson is the player's own."""
    if isinstance(card.doer, ByParty):
        return trip is not None and PLAYER in trip.people
    return not card.doer.along and card.doer.crew is not None and _is_player(town, card.doer.crew)


def _is_player(town: Town, who: Target) -> bool:
    if isinstance(who, StateTarget):
        return pupil(town.plan.catalogue, who.state, town.facts.value((Fact.STATE, who.state))) == PLAYER
    return who == PersonTarget(PLAYER)


def _was_on(town: Town, card: Card, trip: Trip | None) -> bool:
    if trip:
        return PLAYER in (*trip.people, *trip.along)
    return not isinstance(card.doer, ByParty) and card.doer.crew is not None and _is_player(town, card.doer.crew)


def lifted(town: Town) -> Economy:
    """Each top is lifted once, as its `when` first holds, whatever becomes of it later. A lesson's top is for whoever had the lesson."""
    economy = town.economy
    effects = town.plan.catalogue.effects
    for effect in town.plan.lifts:
        skill = lift_of(effect)
        assert skill is not None
        had = economy.skills.get(skill, NEW)
        twice = is_second(effect) and any(is_second(effects[e]) for e in had.lifts)
        if effect.id in had.lifts or twice or not acts(town, effect) or not _for_player(town, effect):
            continue
        most = max(A_LESSON, _room(town, skill))
        now = replace(_at(had, economy.time), lifts=(*had.lifts, effect.id), ahead=min(most, had.ahead + had.saved), saved=0)
        economy = _with(economy, {skill: now})
    return economy


def _for_player(town: Town, effect: Effect) -> bool:
    return all(_is_player(town, who) for who in effect.within if isinstance(who, StateTarget | PersonTarget))


def _with(economy: Economy, changed: Mapping[SkillId, Learned]) -> Economy:
    skills = {**economy.skills, **changed}
    return replace(economy, skills={s: skills[s] for s in sorted(skills)})


def rising(town: Town, each: Mapping[PersonId, Hands]) -> tuple[Hands, Mapping[SkillId, Fraction]]:
    """The player's hands on their own lessons, and hand-hours an hour towards each skill before any head start. A card that passes
    by itself teaches for as long as it runs."""
    lessons, out = dict[CardId, Fraction](), dict[SkillId, Fraction]()
    for ident, hands in each.get(PLAYER, {}).items():
        card = town.plan.catalogue.cards[ident]
        if (skill := skill_of(card, town.facts)) is None or not hands:
            continue
        if not card.lesson:
            out[skill] = out.get(skill, NONE) + hands
        elif _taught(town, card, state.trip if (state := town.economy.cards.get(ident)) else None):
            lessons[ident] = hands
    for ident, state in town.economy.cards.items():
        card = town.plan.catalogue.cards[ident]
        if by_level(card) and under_way(state) and not state.held and (skill := skill_of(card, town.facts)):
            out[skill] = out.get(skill, NONE) + WHOLE
    return lessons, {skill: n * _sharper(town, skill) for skill, n in out.items()}


def _sharper(town: Town, skill: SkillId) -> Fraction:
    by = Fraction(1)
    for effect in sharper_of(town.plan.catalogue).get(skill, ()):
        if isinstance(effect.amount, Fraction) and acts(town, effect):
            by *= effect.amount
    return by


def _room(town: Town, skill: SkillId) -> int:
    """Hand-seconds that its head start holds, 0 where none acts."""
    effect = head_starts(town.plan.catalogue).get(skill)
    return (effect.head_start or 0) * HOUR if effect and acts(town, effect) else 0


def gained(learned: Learned, more: int, top: int, room: int) -> Learned:
    """So much work more. What is ahead gives as much again until it is used up, and nothing is kept past the top but in the room
    that a head start has."""
    there = learned.work.start_value
    kept = min(more, max(0, top - there))
    twice = min(kept, learned.ahead, max(0, top - there - kept))
    now = there + kept + twice
    ahead = learned.ahead - twice
    spent = learned.spent or bool(room and learned.ahead and not ahead)
    free = 0 if spent else max(0, room - ahead - learned.saved)
    saved = learned.saved + min(free, more - kept)
    part = learned.part if now < top or free > more - kept else 0
    return replace(learned, work=replace(learned.work, start_value=now), ahead=ahead, part=part, saved=saved, spent=spent)


def practised(town: Town, each: Mapping[PersonId, Hands], to: int) -> Mapping[SkillId, Learned]:
    """Every skill at `to`, with these hands on the cards since the economy's own time."""
    now, effects = town.economy.time, town.plan.catalogue.effects
    lessons, rates = rising(town, each)
    out = {skill: _at(learned, to) for skill, learned in town.economy.skills.items()}
    for skill, rate in rates.items():
        if skill in out:
            more, part = divmod(out[skill].part + moved(rate, now, to), RATE_SCALE)
            out[skill] = gained(replace(out[skill], part=part), more, reach(out[skill], effects).whole, _room(town, skill))
    for ident, hands in lessons.items():
        if skill := skill_of(town.plan.catalogue.cards[ident], town.facts):
            out[skill] = _save(out.get(skill, _at(NEW, to)), _worked(hands, now, to))
    return {skill: out[skill] for skill in sorted(out)}


def _at(learned: Learned, to: int) -> Learned:
    return replace(learned, work=Segment(to, learned.work.start_value, 0))


def _save(learned: Learned, more: int) -> Learned:
    return replace(learned, saved=min(A_LESSON, learned.saved + more))


def _worked(rate: Fraction, since: int, to: int) -> int:
    """Hand-seconds, which add up exactly wherever the span is cut."""
    return int(rate * to) - int(rate * since)


def turns_at(town: Town, each: Mapping[PersonId, Hands]) -> list[tuple[Fraction, int]]:
    """What a level, an amount of practice or the end of a head start waits for: the pace, and what is left in thousandths of a
    hand-second, as spans.reaches reads them."""
    out: list[tuple[Fraction, int]] = []
    for skill, rate in rising(town, each)[1].items():
        learned = town.economy.skills.get(skill, NEW)
        there, following = learned.work.start_value, reach(learned, town.plan.catalogue.effects).next
        if following is None:
            continue
        left = min([following, *(mark for of, mark in practice(town.plan.catalogue) if of == skill and mark > there)]) - there
        half = -(-left // 2)
        out.append((rate, (min(half, learned.ahead) if learned.ahead else left) * RATE_SCALE - learned.part))
    return out


def came_back(town: Town, card: Card, trip: Trip | None, work: Fraction) -> Economy:
    """A stage that took its time and not hands: its hours of work count as they come home, in equal parts for those who went. One
    the player was on is then the last their own hands worked (EN155)."""
    skill = skill_of(card, town.facts)
    if skill and _was_on(town, card, trip):
        town = replace(town, economy=replace(town.economy, last_work=skill))
    mine = PLAYER in trip.people if trip else not isinstance(card.doer, ByParty) and card.doer.crew == PersonTarget(PLAYER)
    learned = town.economy.skills.get(skill, NEW) if skill else NEW
    if skill is None or not mine:  # A party can be of nobody but the player, who goes along.
        return town.economy
    more = int(work * HOUR / (len(trip.people) if trip else 1))
    if not more:
        return town.economy
    if card.lesson:
        return _with(town.economy, {skill: _save(_at(learned, town.economy.time), more)})
    if skill not in town.economy.skills:
        return town.economy
    return _with(town.economy, {skill: gained(learned, more, reach(learned, town.plan.catalogue.effects).whole, _room(town, skill))})


def drilled(town: Town, card: Card, trip: Trip | None) -> Economy:
    """What a card's own practice adds as it finishes, whole for the player, and nothing for anybody else."""
    skill = skill_of(card, town.facts)
    if not card.practice_hh or skill is None or skill not in town.economy.skills or not _was_on(town, card, trip):
        return town.economy
    learned = town.economy.skills[skill]
    whole = reach(learned, town.plan.catalogue.effects).whole
    return _with(town.economy, {skill: gained(learned, int(card.practice_hh * HOUR), whole, _room(town, skill))})


def skills_now(town: Town, each: Mapping[PersonId, Hands]) -> tuple[SkillNow, ...]:
    """Every skill that has had a lift or been practised."""
    rates = rising(town, each)[1]
    out: list[SkillNow] = []
    for skill, learned in town.economy.skills.items():
        at = reach(learned, town.plan.catalogue.effects)
        pace = rates.get(skill, NONE) * (2 if learned.ahead else 1) if at.next is not None else NONE
        out.append(SkillNow(skill, at.level, at.top, learned.work.start_value, at.next, at.whole, pace, learned.saved, learned.ahead))
    return tuple(out)
