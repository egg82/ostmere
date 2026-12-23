"""What can come of a card for one party, and which of it does. The board and the roll ask the same function (EN47, EN48, EN49)."""
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from math import lcm

from ...design.cards import Card, Outcome, Sets, SetTo
from ...design.catalogue import Catalogue
from ...design.conditions import Fact, Name, Value
from ...design.effects import Do, Effect, Event, On
from ...design.evaluate import first, reads
from ...design.ids import PLAYER, OutcomeId, PersonId, StateId
from ...engine.core.ids import CardId, SkillId
from ..skills.tops import NEW, reach
from ..stores import Town, acts
from ..went import over

WORST = Event("game:worst_outcome", None)
COMBAT = SkillId("combat")
"""The skill whose level moves the odds. The rate names it in words alone."""


@dataclass(frozen=True)
class Odds:
    """What the card shows and what the roll uses: one value, from one function (EN48)."""

    known: bool
    """False: the screen says nobody knows, and gets no figures."""
    chances: tuple[tuple[OutcomeId, Fraction], ...]
    """Those that can happen to this party, adding up to exactly 1."""


def built(effect: Effect) -> bool:
    """A rate on odds that acts. The rest wait in economy/owners.py."""
    return WORST in effect.reaches


def odds_now(town: Town, card: Card, party: tuple[PersonId, ...], settings: Mapping[StateId, Value]) -> Odds:
    """If these went now with the card set so. Nothing in it is written down, so asking changes nothing."""
    put: dict[Name, Value | frozenset[str]] = {(Fact.STATE, state): value for state, value in settings.items()}
    if party:
        put |= {(Fact.SENT, card.id): frozenset(str(p) for p in party), (Fact.PARTY, card.id): len(party)}
    facts = over(town, put)
    chances = {o.id: first(o.odds, facts.holds) or Fraction(0) for o in card.outcomes if facts.holds(o.when)}
    whole = sum(chances.values(), Fraction(0))
    if not whole:
        raise ValueError(f"nothing can come of {card.id} for this party")
    chances = _less_of_the_worst(town, card, party, {name: n / whole for name, n in chances.items()})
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


def hurts(catalogue: Catalogue, card: Card, outcome: Outcome) -> bool:
    """Somebody is off their feet or worse by it, whether the outcome sets that or its line does as it is told."""
    told = catalogue.lines.get(f"{card.id}={outcome.id}", ())
    return any(_lays_up(catalogue, sets) for sets in (outcome.sets, *(line.sets for line in told)))


def _lays_up(catalogue: Catalogue, sets: Sets) -> bool:
    own = {name[1] for cases in catalogue.people.values() for case in cases for name in reads(case.when) if name[0] is Fact.STATE}
    return any(str(state) in {*own, f"{PLAYER}_is"} and isinstance(to, SetTo) and to.value == "hurt" for state, to in sets.items())


def _less_of_the_worst(town: Town, card: Card, party: tuple[PersonId, ...], chances: dict[OutcomeId, Fraction]) -> dict[OutcomeId, Fraction]:
    """What the player's levels take off the outcomes that hurt somebody, or off the last where none does, in proportion. The first
    listed, which is the good one, gets it."""
    rates = [e for e in town.plan.catalogue.effects.values() if e.on is On.ODDS and built(e) and acts(town, e)]
    if PLAYER not in party or not rates or len(chances) < 2:
        return chances
    good, *others = chances
    worst = [o.id for o in card.outcomes if o.id in others and hurts(town.plan.catalogue, card, o)] or others[-1:]
    learned = town.economy.skills.get(COMBAT, NEW)
    levels = reach(learned, town.plan.catalogue.effects).level - learned.old
    points = sum((e.amount for e in rates if isinstance(e.amount, Fraction) and e.op is Do.TAKE), Fraction(0)) * levels / 100
    there = sum((chances[name] for name in worst), Fraction(0))
    less = min(points, there)
    if not less:
        return chances
    return {name: n + less if name == good else n - less * n / there if name in worst else n for name, n in chances.items()}
