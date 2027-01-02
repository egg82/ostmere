"""How far each skill can rise and how far it has (EN60): read from the lifts it has had and the hand-hours the player has put in."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cache, lru_cache
from itertools import accumulate
from math import prod

from ...design.cards import Card
from ...design.conditions import Fact, Facts
from ...design.effects import Do, Effect, Meant, On, SkillTarget, StateTarget, Top
from ...design.evaluate import first
from ...design.ids import EffectId
from ...engine.core.ids import CardId, SkillId
from ..settling.counts import number
from ..state import Learned

HOUR = 3_600
OF_THE_HEAT = "share_of_forge_heat"
"""A rate's unit: so much of the forge's heat, which is the pace of every job that goes by Smithing."""
FASTER = Fraction(11, 10)
"""What a level makes its card's work go by, one on top of the other (engine.md, section 13, 9; numbers/units.md)."""
STEEPER = Fraction(3, 2)
"""What each level of a part asks against the one before it: 1 to 1.5 to 2.25 (numbers/units.md, "A level")."""
NEW = Learned()


@dataclass(frozen=True)
class Reach:
    """Where a skill stands."""

    level: int
    top: int
    next: int | None
    """Hand-seconds in all at the next level, None at the top."""
    whole: int
    """Hand-seconds in all at the top."""


def lift_of(effect: Effect) -> SkillId | None:
    """The skill whose top it lifts."""
    skills = [t.skill for t in effect.reaches if isinstance(t, SkillTarget)] if effect.on is On.TOP else []
    return skills[0] if skills else None


def is_second(effect: Effect) -> bool:
    """Several rates may lift a skill's second top, each where the others can't. It is lifted once."""
    return any(isinstance(t, SkillTarget) and t.top is Top.SECOND for t in effect.reaches)


def steps(effect: Effect) -> tuple[int, ...]:
    """Hand-seconds for each level of the part that a lift opens."""
    assert isinstance(effect.amount, Fraction) and effect.sized_hh is not None
    return _parted(int(effect.amount), effect.sized_hh)


@cache
def _parted(levels: int, sized_hh: Fraction) -> tuple[int, ...]:
    weights = [STEEPER ** n for n in range(levels)]
    marks = [0, *(int(sized_hh * HOUR * w / sum(weights)) for w in accumulate(weights))]
    return tuple(b - a for a, b in zip(marks, marks[1:], strict=False))


class _ById:
    """A catalogue's effects never change, and are too many to compare."""

    def __init__(self, effects: Mapping[EffectId, Effect]) -> None:
        self.effects = effects

    def __hash__(self) -> int:
        return id(self.effects)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _ById) and other.effects is self.effects


@lru_cache(maxsize=256)
def _marks(of: _ById, lifts: tuple[EffectId, ...]) -> tuple[int, ...]:
    """Hand-seconds in all at each level that the lifts opened."""
    return tuple(accumulate(n for lift in lifts for n in steps(of.effects[lift])))


@lru_cache(maxsize=256)
def _quickens(of: _ById, lifts: tuple[EffectId, ...]) -> tuple[bool, ...]:
    """Whether each level that the lifts opened makes work faster."""
    return tuple(not of.effects[lift].same_pace for lift in lifts for _ in steps(of.effects[lift]))


def reach(learned: Learned, effects: Mapping[EffectId, Effect]) -> Reach:
    marks = _marks(_ById(effects), learned.lifts)
    risen = sum(mark <= learned.work.start_value for mark in marks)
    return Reach(learned.old + risen, learned.old + len(marks), marks[risen] if risen < len(marks) else None, marks[-1] if marks else 0)


def speed(learned: Learned, effects: Mapping[EffectId, Effect]) -> Fraction:
    """The sheets' figures are for the level the player had as they began, so only what has come since counts."""
    return FASTER ** sum(_quickens(_ById(effects), learned.lifts)[:reach(learned, effects).level - learned.old])


def of_the_work(effect: Effect) -> Effect:
    """So many times the work that jobs want is, with the same hands, that much less of their pace."""
    if effect.meant is not Meant.WORK or effect.op is not Do.TIMES or not isinstance(effect.amount, Fraction):
        return effect
    return replace(effect, on=On.SPEED, amount=1 / effect.amount, meant=None)


def paced(card: Card, facts: Facts, rates: Mapping[CardId, tuple[Effect, ...]]) -> Fraction:
    """Times the card's pace, by the rates on it that hold (plan.paced), hands and a party that is out alike."""
    held = [rate for rate in rates.get(card.id, ()) if facts.holds(rate.when)]
    return prod((_times(r, facts) for r in held if not any(r.id in o.takes_over for o in held)), start=Fraction(1))


def _times(rate: Effect, facts: Facts) -> Fraction:
    """What is taken of the forge's heat is added up first: six who take 8 in a hundred each leave 52."""
    assert isinstance(rate.amount, Fraction)
    if rate.unit != OF_THE_HEAT:
        return rate.amount
    return max(Fraction(0), 1 + rate.amount * sum(number(facts.value((Fact.STATE, t.state))) for t in rate.each if isinstance(t, StateTarget)))


def faster(card: Card, facts: Facts, skills: Mapping[SkillId, Learned], effects: Mapping[EffectId, Effect],
           rates: Mapping[CardId, tuple[Effect, ...]]) -> Fraction:
    """What an hour on it is worth, by the level of its skill (EN60) and the card's own pace. A lesson takes as long at any level."""
    skill = None if card.lesson else first(card.skill, facts.holds)
    return paced(card, facts, rates) * (speed(skills.get(skill, NEW), effects) if skill else 1)
