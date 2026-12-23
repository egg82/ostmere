"""The economy's share of a save. Time is whole seconds since the save began and quantities are engine units (engine/core/units.py),
so every number here is an int. Every segment starts at `time`."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from ..design.conditions import Value
from ..design.ids import BillId, CrewId, EffectId, OutcomeId, PersonId, PlaceId, StateId
from ..engine.core.ids import CardId, MixId, SkillId, StoreId
from ..engine.core.segments import Segment
from ..engine.core.state import Pause, StoreState
from ..engine.mixes.mixes import Mix
from ..engine.orders.orders import Condition as Threshold
from ..engine.orders.orders import Latch


@dataclass(frozen=True)
class MixRule:
    """While `when` holds and no `unless` does, `mix` runs over the owner's own. The first rule that is on wins."""

    when: Threshold
    unless: tuple[Threshold, ...]
    mix: MixId


@dataclass(frozen=True)
class Day:
    """One person's or crew's time. `active` is the player's choice; a rule's mix over it is worked out, never saved."""

    active: MixId | None
    rules: tuple[MixRule, ...] = ()
    latches: tuple[Latch, ...] = ()


@dataclass(frozen=True)
class Trip:
    """One party out on one job. Settings and hours are read as it leaves and don't change under it."""

    people: tuple[PersonId, ...]
    """Those picked, in the order of the card's `come`. `sent:` and `party:` count these."""
    along: tuple[PersonId, ...]
    left_at: int
    back_at: int
    settings: Mapping[StateId, Value]


@dataclass(frozen=True)
class CardState:
    """Absent from Economy.cards means never touched."""

    stage: int = 0
    pile: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    work: Segment | None = None
    """Hand-seconds put into the stage under way, None between stages."""
    trip: Trip | None = None
    last_trip: Trip | None = None
    """What the card's own marks read, and `sent:` once it is done."""
    turns: int = 0
    """Times it has started afresh, so a retry rolls again (EN50)."""
    held: bool = False
    """Stopped one step short until a visit (EN51)."""


@dataclass(frozen=True)
class Hurt:
    person: PersonId
    cause: EffectId
    bed_until: int
    work_until: int


@dataclass(frozen=True)
class Load:
    """Something on the way, or arrived within the last seven days (EN70)."""

    place: PlaceId
    store: StoreId
    amount: int
    sent_at: int
    lands_at: int


@dataclass(frozen=True)
class PartyRule:
    """The player's rule for who fills a job with one place."""

    choice: str
    card: CardId | None
    """None for every such job."""


@dataclass(frozen=True)
class Orders:
    """The lists the player puts in order. Each owner is one module: chain, carts, bill, parties, stores."""

    chain: tuple[StateId, ...]
    chain_in_force: tuple[StateId, ...]
    """The copy taken at the last light (EN114)."""
    carts: tuple[PlaceId, ...]
    bill: tuple[BillId, ...]
    parties: tuple[PartyRule, ...]
    splits: Mapping[StoreId, Mapping[CardId, int]]
    """Basis points of a shared store. Absent means equal parts (EN57)."""


@dataclass(frozen=True)
class RaidState:
    due_part: Mapping[PlaceId, int]
    """Millionths of a raid owed on each road."""
    spent_guards: frozenset[StateId]
    untold: tuple[tuple[PlaceId, StoreId | None, int], ...]
    """Raids nobody has heard of: where, what went, how much."""


@dataclass(frozen=True)
class Economy:
    time: int
    stores: Mapping[StoreId, StoreState]
    skills: Mapping[SkillId, Segment]
    """Experience. The level is worked out."""
    cards: Mapping[CardId, CardState]
    mixes: tuple[Mix, ...]
    days: Mapping[PersonId | CrewId, Day]
    pauses: tuple[Pause, ...]
    hurts: tuple[Hurt, ...]
    placed: Mapping[PersonId, CrewId]
    """Where the player last put somebody."""
    orders: Orders
    loads: tuple[Load, ...]
    raids: RaidState
    unpaid: frozenset[BillId]
    spent: Mapping[EffectId, int]
    """Seconds used of an effect with `days`, and firings of a ONCE effect."""
    tallies: Mapping[str, int]
    """Counts a measure needs and no other field gives, such as hand-hours by person (EN86). Names are measures.py's."""


@dataclass(frozen=True)
class Finished:
    """A card's stage, handed to the story to apply. The roll is already made."""

    card: CardId
    stage: int
    at: int
    last: bool
    trip: Trip | None
    outcome: OutcomeId | None
