"""What can come of a card for one party, and which of it does. The board and the roll ask the same function (EN47, EN48, EN49)."""
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from math import lcm

from ...design.cards import AddTo, Card, Outcome, Sets, SetTo
from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Fact, Name, Op, Value
from ...design.effects import CardTarget, Do, Effect, Event, Measured, On
from ...design.evaluate import first, reads
from ...design.ids import PLAYER, OutcomeId, PersonId, StateId
from ...engine.core.ids import CardId, SkillId
from ..skills.tops import NEW, reach
from ..stores import Town, acts
from ..went import over

WORST = Event("game:worst_outcome", None)
COMBAT = SkillId("combat")
"""The skill whose level moves the odds. The rate names it in words alone."""
MARKED = Measured("game:marked_people")
"""What a rate on odds counts where it is per marked person in the party (EN107)."""
MARKS: Mapping[PersonId, StateId] = {PersonId(who): StateId(flag) for who, flag in
                                     (("john", "john_arm"), ("davy", "davy_limp"), ("oliver", "oliver_knee"), ("baldwin", "baldwin_thumb"))}
"""Whose lasting mark is which flag. No record on a sheet says so."""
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
    return WORST in effect.reaches or effect.each == (MARKED,) or _betters(effect)


def _betters(effect: Effect) -> bool:
    """Points onto the good outcome of the cards it names (r_ward_walk)."""
    cards = all(isinstance(t, CardTarget) for t in (*effect.reaches, *effect.within))
    return effect.op is Do.ADD and effect.unit == "percent_points" and not effect.each and cards


def odds_now(town: Town, card: Card, party: tuple[PersonId, ...], settings: Mapping[StateId, Value]) -> Odds:
    """If these went now with the card set so. Nothing in it is written down, so asking changes nothing."""
    put: dict[Name, Value | frozenset[str]] = {(Fact.STATE, state): value for state, value in settings.items()}
    if party:
        put |= {(Fact.SENT, card.id): frozenset(str(p) for p in party), (Fact.PARTY, card.id): len(party)}
    facts = over(town, put)
    chances = {o.id: first(o.odds, facts.holds) or Fraction(0) for o in card.outcomes if facts.holds(o.when)}
    whole = sum(chances.values(), Fraction(0))
    if not whole:
        return Odds(town.facts.holds(card.odds_known), ())
    chances = _moved(town, card, party, {name: n / whole for name, n in chances.items()})
    return Odds(town.facts.holds(card.odds_known), tuple(chances.items()))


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


def can_hurt(catalogue: Catalogue, card: Card, chances: tuple[tuple[OutcomeId, int], ...]) -> bool:
    """Of what can come of it for whoever went, something hurts or kills (EN51)."""
    could = {name for name, chance in chances if chance}
    return any(o.id in could and any((
        o.harms,
        _untold(catalogue, card, o),  # until the sheets have `harms`: this line goes with everything under "The stand-in"
    )) for o in card.outcomes)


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
    marked = sum(who in party and (Fact.STATE, flag) not in read and town.facts.holds(Atom(Fact.STATE, flag, Op.TRUE, None))
                 for who, flag in MARKS.items())
    out = Fraction(0)
    for effect in rates:
        if WORST not in effect.reaches and isinstance(effect.amount, Fraction):
            if effect.each == (MARKED,):
                out += effect.amount * marked
            elif CardTarget(card.id) in effect.reaches:
                out += effect.amount
    return out / 100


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


# The stand-in: until an outcome on the sheets says `harms` (ruling 457). It goes whole, with the one line in can_hurt that calls it.
_STUNG = frozenset({"one", "two"})
HARM: Mapping[StateId, frozenset[str]] = {StateId(name): values for name, values in {
    **dict.fromkeys(("kept_deaths", "caught", "deep_hurt", "deep_hurt_2", "clawed", "hurt_by", "hurt_near", "hurt_far", "hurt_house", "birth_was",
                     "fell_far", "fell_past", "fell_den", "crack_fell_1", "crack_fell_2", "crack_fell_3",
                     "frost_1", "frost_2", "frost_3", "frost_4", "frost_5"), frozenset[str]()),
    "cat_went": frozenset({"hurt"}), "dog_went": frozenset({"hurt", "killed"}), "wedge_went": frozenset({"burned", "killed"}),
    "wasps_stung": _STUNG, "nest_stung": _STUNG}.items()}
"""The states by which an outcome says that it hurt, laid up or killed somebody where nobody's own state does, each with the values that
mean it, or none for any. No field on an outcome says so."""


def _untold(catalogue: Catalogue, card: Card, outcome: Outcome) -> bool:
    return hurts(catalogue, card, outcome) or _says_so(outcome.sets)


def _says_so(sets: Sets) -> bool:
    return any(state in HARM and (isinstance(to, AddTo) or to.value is not None and (not HARM[state] or to.value in HARM[state])) for state, to in sets.items())


def hurts(catalogue: Catalogue, card: Card, outcome: Outcome) -> bool:
    """Somebody is off their feet or worse by it, whether the outcome sets that or its line does as it is told."""
    told = catalogue.lines.get(f"{card.id}={outcome.id}", ())
    return any(_lays_up(catalogue, sets) for sets in (outcome.sets, *(line.sets for line in told)))


def _lays_up(catalogue: Catalogue, sets: Sets) -> bool:
    own = {name[1] for cases in catalogue.people.values() for case in cases for name in reads(case.when) if name[0] is Fact.STATE}
    return any(str(state) in {*own, f"{PLAYER}_is"} and isinstance(to, SetTo) and to.value == "hurt" for state, to in sets.items())
