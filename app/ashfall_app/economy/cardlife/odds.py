"""What can come of a card for one party, and which of it does. The board and the roll ask the same function (EN47, EN48, EN49)."""
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from math import lcm

from ...design.cards import ByCrew, Card
from ...design.conditions import Atom, Fact, Facts, Name, Op, Value
from ...design.effects import CardTarget, Do, Effect, Event, Measured, On, PersonTarget, SkillTarget, StateTarget
from ...design.evaluate import first, reads
from ...design.ids import PLAYER, WALK_ALONE, alone, OutcomeId, PersonId, StateId
from ...engine.core.ids import CardId, SkillId
from ..skills.tops import NEW, reach
from ..stores import Town, acts
from ..went import over

WORST = Event("game:worst_outcome", None)
COMBAT = SkillId("combat")
"""The skill whose level moves the odds. The rate names it in words alone."""
MARKED = Measured("game:marked_people")
"""What a rate on odds counts where it is per marked person in the party (EN107)."""
LEAST_WORST = Fraction(1, 100)
"""Ruling 442."""
LEAST_GOOD = Fraction(1, 20)
"""EN107."""


@dataclass(frozen=True)
class Odds:
    """What the card shows and what the roll uses: one value, from one function (EN48)."""

    known: bool
    """False: the screen says nobody knows, and gets no figures."""
    chances: tuple[tuple[OutcomeId, Fraction], ...]
    """Those that can happen to this party, adding up to exactly 1. Empty: nothing can come of the card as it is set, and nobody goes."""


def built(effect: Effect) -> bool:
    """A rate on odds that acts. The rest wait in economy/owners.py."""
    return WORST in effect.reaches or effect.each == (MARKED,) or _betters(effect) or _theirs(effect) or _alone(effect) or _named(effect)


def _betters(effect: Effect) -> bool:
    """Points onto the good outcome of the cards it names (r_ward_walk), or of those that go by a skill it names (ii-7/r_wayfind_john)."""
    cards = all(isinstance(t, CardTarget | SkillTarget) for t in effect.reaches) and all(isinstance(t, CardTarget) for t in effect.within)
    return effect.op is Do.ADD and effect.unit == "percent_points" and not effect.each and cards


def _theirs(effect: Effect) -> bool:
    """Points onto the good outcome of the cards it is within, where a townsperson it names is in them (ii-3/r_davy_odds)."""
    named = all(isinstance(t, PersonTarget) and t.person != PLAYER for t in effect.reaches)
    cards = bool(effect.within) and all(isinstance(t, CardTarget) for t in effect.within)
    return effect.op is Do.ADD and effect.unit == "percent_points" and not effect.each and named and cards


def _alone(effect: Effect) -> bool:
    """Points onto the good outcome of the cards it is within while the player is the only one of the party (ii-7/r_dog_guard)."""
    on_player = effect.scope == WALK_ALONE and effect.reaches == (PersonTarget(PLAYER),)
    return effect.op is Do.ADD and effect.unit == "percent_points" and not effect.each and on_player


def _named(effect: Effect) -> bool:
    """Points off the good outcome of every card while whoever a choice of who names is in the party (ii-2/r_mark)."""
    states = bool(effect.within) and effect.reaches == effect.within and all(isinstance(t, StateTarget) for t in effect.within)
    return effect.op is Do.TAKE and effect.unit == "percent_points" and not effect.each and states


def _in_it(town: Town, card: Card, party: tuple[PersonId, ...], effect: Effect) -> bool:
    """Somebody it names is in the party, or is who the card is for."""
    holder = card.doer.crew if isinstance(card.doer, ByCrew) else None
    if isinstance(holder, StateTarget):
        there = {*party, town.facts.value((Fact.STATE, holder.state))}
    else:
        there = {*party, holder.person if isinstance(holder, PersonTarget) else None}
    return CardTarget(card.id) in effect.within and any(isinstance(t, PersonTarget) and t.person in there for t in effect.reaches)


def odds_now(town: Town, card: Card, party: tuple[PersonId, ...], settings: Mapping[StateId, Value]) -> Odds:
    """If these went now with the card set so. Nothing in it is written down, so asking changes nothing."""
    put: dict[Name, Value | frozenset[str]] = {(Fact.STATE, state): value for state, value in settings.items()}
    if party:
        put |= {(Fact.SENT, card.id): frozenset(str(p) for p in party), (Fact.PARTY, card.id): len(party)}
    return odds_of(town, card, party, over(town, put))


def odds_of(town: Town, card: Card, party: tuple[PersonId, ...], facts: Facts) -> Odds:
    """The same by facts that already say who goes."""
    chances = {o.id: first(o.odds, facts.holds) or Fraction(0) for o in card.outcomes if facts.holds(o.when)}
    whole = sum(chances.values(), Fraction(0))
    if not whole:
        return Odds(town.facts.holds(card.odds_known), ())
    chances = _moved(town, card, party, {name: n / whole for name, n in chances.items()})
    return Odds(town.facts.holds(card.odds_known), tuple(chances.items()))


def percents(chances: tuple[Fraction, ...]) -> tuple[int, ...]:
    """Whole percents adding up to 100, for chances that add up to 1. One above nothing gets at least 1 and one short of certain at
    most 99 (SC29); the rest goes by largest remainder. The sheets give a card far fewer than 100 outcomes."""
    shown = [max(1, int(c * 100)) if c else 0 for c in chances]
    while (left := 100 - sum(shown)) and any(chances):
        step = 1 if left > 0 else -1
        can = [i for i, c in enumerate(chances) if c and (step > 0 or shown[i] > 1)]
        shown[max(can, key=lambda i: step * (chances[i] * 100 - shown[i]))] += step
    return tuple(shown)


def parts(odds: Odds) -> tuple[tuple[OutcomeId, int], ...]:
    """The same chances exactly, in whole numbers for the save."""
    whole = lcm(*(n.denominator for _, n in odds.chances))
    return tuple((name, int(n * whole)) for name, n in odds.chances)


def roll(seed: int, card: CardId, turn: int, chances: tuple[tuple[OutcomeId, int], ...]) -> OutcomeId:
    """Decided by the save's seed, the card and its try (`turn` is CardState.turns) alone, never by the clock or how often the game
    was opened (EN49)."""
    drawn = Fraction(int.from_bytes(sha256(f"{seed}:{card}:{turn}".encode()).digest()[:8]), 2 ** 64) * sum(n for _, n in chances)
    for name, chance in chances:
        if drawn < chance:
            return name
        drawn -= chance
    raise ValueError(f"{card} has nothing to roll for")


def can_hurt(card: Card, chances: tuple[tuple[OutcomeId, int], ...]) -> bool:
    """Of what can come of it for whoever went, something hurts or kills (EN51)."""
    could = {name for name, chance in chances if chance}
    return any(o.harms and o.id in could for o in card.outcomes)


def _moved(town: Town, card: Card, party: tuple[PersonId, ...], chances: dict[OutcomeId, Fraction]) -> dict[OutcomeId, Fraction]:
    """The points of every rate on odds, added together once (ruling 445). The good outcome is the first listed that can happen."""
    could = [name for name, n in chances.items() if n]
    rates = [e for e in town.plan.catalogue.effects.values() if e.on is On.ODDS and built(e) and acts(town, e)]
    if len(could) < 2 or not rates:
        return chances
    good = could[0]
    out = _shifted(chances, good, _points(town, card, party, rates))
    worst = [o.id for o in card.outcomes if o.worst and o.id != good and o.id in could]
    there = sum((out[name] for name in worst), Fraction(0))
    less = min(_levelled(town, party, rates), there - LEAST_WORST)
    if less <= 0:
        return out
    return {name: n + less if name == good else n - less * n / there if name in worst else n for name, n in out.items()}


def _points(town: Town, card: Card, party: tuple[PersonId, ...], rates: list[Effect]) -> Fraction:
    """What goes onto the good outcome from all the others, or off it onto them where it is below none."""
    read = {name for o in card.outcomes for case in o.odds for name in reads(case.when)}
    marked = len(_marked(town, party, read))
    skill = first(card.skill, town.facts.holds)
    by = {CardTarget(card.id), *([SkillTarget(skill)] if skill else [])}
    out = Fraction(0)
    for effect in rates:
        if WORST not in effect.reaches and isinstance(effect.amount, Fraction):
            if effect.each == (MARKED,):
                out += effect.amount * marked
            elif (by.intersection(effect.reaches) or _theirs(effect) and _in_it(town, card, party, effect)
                  or _alone(effect) and alone(party) and CardTarget(card.id) in effect.within):
                out += effect.amount
            elif _named(effect) and any(town.facts.value((Fact.STATE, t.state)) in party for t in effect.reaches if isinstance(t, StateTarget)):
                out -= effect.amount
    return out / 100


def _marked(town: Town, party: tuple[PersonId, ...], read: set[Name]) -> set[PersonId]:
    """Whoever of the party carries a lasting mark, each once. A choice of who marks the one it names, and never the player."""
    out = set[PersonId]()
    for name, whose in town.plan.catalogue.marks.items():
        if (Fact.STATE, name) in read:
            continue
        if whose == "value":
            out |= {who for who in party if who != PLAYER and town.facts.value((Fact.STATE, name)) == who}
        elif whose in party and town.facts.holds(Atom(Fact.STATE, name, Op.TRUE, None)):
            out.add(whose)
    return out


def _shifted(chances: dict[OutcomeId, Fraction], good: OutcomeId, points: Fraction) -> dict[OutcomeId, Fraction]:
    """To or from the others in proportion."""
    rest = 1 - chances[good]
    points = max(min(points, rest), min(LEAST_GOOD - chances[good], Fraction(0)))
    if not points or not rest:
        return chances
    return {name: n + points if name == good else n * (rest - points) / rest for name, n in chances.items()}


def _levelled(town: Town, party: tuple[PersonId, ...], rates: list[Effect]) -> Fraction:
    """What the player's levels take off the outcomes marked `worst` (rulings 442 and 443)."""
    if PLAYER not in party:
        return Fraction(0)
    learned = town.economy.skills.get(COMBAT, NEW)
    levels = reach(learned, town.plan.catalogue.effects).level - learned.old
    points = sum((e.amount for e in rates if WORST in e.reaches and e.op is Do.TAKE and isinstance(e.amount, Fraction)), Fraction(0))
    return points * levels / 100
