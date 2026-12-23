"""What fills a need along with a rate or a card, and how much slower a need that is low makes the player's hands."""
from collections.abc import Iterable, Set
from fractions import Fraction

from ...design.conditions import Atom, Fact
from ...design.facts import KeptFacts
from ...design.opening.needs import Need, NeedFill
from ...engine.core.state import Pause
from ..shares import WHOLE, Source, Use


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


def _amount(fill: NeedFill, facts: KeptFacts) -> Fraction:
    by = fill.amount
    for case in fill.times:
        by *= case.value if facts.holds(case.when) else 1
    return by


def pace(needs: tuple[Need, ...], facts: KeptFacts) -> Fraction:
    """Of the player's hands."""
    by = WHOLE
    for need in needs:
        if (slow := need.slows) and facts.holds(Atom(Fact.STATE, slow.state)) and facts.holds(slow.when):
            by *= slow.hands
    return by
