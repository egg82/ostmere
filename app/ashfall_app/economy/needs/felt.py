"""What fills a need along with a rate or a card, and how much slower a need that is low makes the player's hands."""
from collections.abc import Iterable, Mapping, Set
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Atom, Fact
from ...design.effects import Effect, StoreTarget
from ...design.facts import KeptFacts
from ...design.ids import StateId
from ...design.opening.needs import Need, NeedFill
from ...engine.core.ids import CardId
from ...engine.core.state import Pause
from ..shares import WHOLE, Amounts, Source, Use


def filling(needs: tuple[Need, ...], facts: KeptFacts, running: Set[Source], pauses: Iterable[Pause]) -> tuple[Use, ...]:
    """`running` has the rates that act now. One of them that waits for its store fills nothing."""
    waits = {str(p.runner) for p in pauses}
    out: list[Use] = []
    for need in needs:
        fill = need.fill
        if fill and fill.card is not None:
            out.append(Use(fill.card, makes=((need.store, _amount(fill, facts)),), worked=True))
        elif fill and fill.rate is not None and fill.rate in running and str(fill.rate) not in waits:
            out.append(Use(fill.rate, makes=((need.store, _amount(fill, facts)),)))
    return tuple(out)


def by_hand(effect: Effect) -> Amounts:
    """What it makes in one hand-hour."""
    assert isinstance(effect.amount, Fraction)
    return tuple((t.store, effect.amount) for t in effect.reaches if isinstance(t, StoreTarget))


def with_work(uses: Iterable[Use], made: Mapping[CardId, Amounts]) -> list[Use]:
    """`made` comes with the need that the same work fills, where it fills one: a card is one use, whose hands are counted once."""
    on_needs = tuple(replace(u, makes=(*u.makes, *made.get(CardId(u.source), ()))) if u.worked else u for u in uses)
    alone = made.keys() - {u.source for u in on_needs}
    return [*on_needs, *(Use(card, makes=more, worked=True) for card, more in made.items() if card in alone)]


def _amount(fill: NeedFill, facts: KeptFacts) -> Fraction:
    by = fill.amount
    for case in fill.times:
        by *= case.value if facts.holds(case.when) else 1
    return by


def slowing(needs: tuple[Need, ...], facts: KeptFacts) -> frozenset[StateId]:
    return frozenset(slow.state for need in needs if (slow := need.slows) and facts.holds(Atom(Fact.STATE, slow.state)))


def pace(needs: tuple[Need, ...], facts: KeptFacts, slowed: Set[StateId]) -> Fraction:
    """Of the player's hands, slowed by those needs. None of them slows any once the opening is over."""
    by = WHOLE
    for need in needs:
        if (slow := need.slows) and slow.state in slowed and facts.holds(slow.when):
            by *= slow.hands
    return by
