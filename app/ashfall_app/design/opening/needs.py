"""The needs of the opening (needs.jsonl). How much there is of one, its cap and its drains are rates like any store's; here is what
those can't say."""
from dataclasses import dataclass
from fractions import Fraction

from ...engine.core.ids import CardId, StoreId
from ..conditions import Cases, Condition
from ..ids import EffectId, StateId


@dataclass(frozen=True)
class NeedFill:
    """What fills a need, an hour. One of `rate` and `card` is named."""

    rate: EffectId | None
    """It comes while this rate runs, and not while that waits for its store."""
    card: CardId | None
    """It comes for each hand-hour on this card."""
    amount: Fraction
    times: Cases[Fraction] = ()
    """Each that holds multiplies it."""


@dataclass(frozen=True)
class NeedSlows:
    """The player's hands go at `hands` of their pace while `state` and `when` hold."""

    state: StateId
    when: Condition
    hands: Fraction


@dataclass(frozen=True)
class Need:
    store: StoreId
    fill: NeedFill | None = None
    slows: NeedSlows | None = None
