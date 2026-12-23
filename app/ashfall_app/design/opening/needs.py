"""The needs of the opening (needs.jsonl). How much there is of one, its cap and its drains are rates like any store's; here is what
those can't say."""
from dataclasses import dataclass
from enum import Enum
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


class Tone(Enum):
    """How the page colours a need."""

    COLD = "cold"
    HUNGRY = "hungry"
    TIRED = "tired"


@dataclass(frozen=True)
class NeedTold:
    """The page tells of the need while `state` and `opens` hold. Its words are the page's own, `need:<state>` and `need_cost:<state>`."""

    state: StateId
    opens: Condition
    tone: Tone
    times: Fraction
    """What the state multiplies: the pace of the player's hands, or what the need loses an hour."""


@dataclass(frozen=True)
class Need:
    store: StoreId
    fill: NeedFill | None = None
    slows: NeedSlows | None = None
    told: NeedTold | None = None
