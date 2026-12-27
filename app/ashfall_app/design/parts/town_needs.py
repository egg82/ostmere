"""The town's needs (needs.jsonl beside the stretches' folders; format.md, "Standing cards"): one of each for everybody, from the
hand-over on. The opening's needs are design/opening/needs.py."""
from dataclasses import dataclass
from fractions import Fraction

from ...engine.core.ids import CardId, StoreId
from ..conditions import Condition
from ..ids import EffectId


@dataclass(frozen=True)
class FiresOut:
    """`count` of these rates have a fire that is out now. One that hasn't been lit yet isn't out."""

    count: int
    of: tuple[EffectId, ...]


@dataclass(frozen=True)
class StoreEmpty:
    """Nothing in the store and nothing behind it, until it holds an hour of what is eaten."""

    store: StoreId


@dataclass(frozen=True)
class WorkedOut:
    """The `hours` of work that each pair of hands has in it are gone. It goes when all of it is back."""

    hours: Fraction


@dataclass(frozen=True)
class NeedOn:
    brought: FiresOut | StoreEmpty | WorkedOut
    slows: Fraction
    """The percent that everybody works slower by."""
    when: Condition


@dataclass(frozen=True)
class Gives:
    """What an hour of a job gives back of a need, in hours of work, while `when` holds and, with `lit`, the fire of one of those rates
    burns."""

    hours: Fraction
    when: Condition
    lit: tuple[EffectId, ...] = ()


@dataclass(frozen=True)
class Meets:
    """A standing card's `meets`: the need it is for, and what it gives back. The first that holds counts."""

    need: str
    gives: tuple[Gives, ...]


@dataclass(frozen=True)
class TownNeed:
    id: str
    on: tuple[NeedOn, ...]
    """The last entry that holds is the one that counts."""
    met_by: tuple[CardId, ...]
    """The jobs that end it, in the order the page shows them."""
