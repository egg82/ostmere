"""How one person's or crew's time is saved: the mixes, the rules over them and the tap that has the hands."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from ...design.ids import StateId
from ...engine.core.ids import CardId, MixId, SkillId, StoreId


@dataclass(frozen=True)
class CardShare:
    card: CardId
    share_bp: int


@dataclass(frozen=True)
class MixShare:
    """Another mix dropped into this one, all its shares scaled by `share_bp`."""

    mix: MixId
    share_bp: int


type Part = CardShare | MixShare


@dataclass(frozen=True)
class Mix:
    """Basis points of one person's or crew's time. They add up to the whole at most; the rest is idle."""

    id: MixId
    name: str
    """What the player called it. Empty for one the game had to make, which goes by the card it was made for until they name it."""
    parts: tuple[Part, ...]


@dataclass(frozen=True)
class StoreLevel:
    """Holds once the store is over, or under, `level`, and goes on holding until it is back at `until`. Engine units."""

    store: StoreId
    over: bool
    level: int
    until: int


@dataclass(frozen=True)
class StoreShares:
    """A StoreLevel whose two levels are parts of what the store has room for at that moment. Basis points."""

    store: StoreId
    over: bool
    share_bp: int
    until_bp: int


OnStore = StoreLevel | StoreShares


@dataclass(frozen=True)
class SeasonIs:
    season: str
    """A value of the state `season`."""


@dataclass(frozen=True)
class NeedIs:
    """Holds while a need of the player's own does: it comes on and lets go at the need's own two levels."""

    state: StateId


@dataclass(frozen=True)
class Otherwise:
    """Always holds."""


type RuleKind = StoreLevel | StoreShares | SeasonIs | NeedIs | Otherwise


@dataclass(frozen=True)
class MixRule:
    """While `when` holds, `mix` runs over the owner's own. The first rule that holds and whose mix can run wins."""

    when: RuleKind
    mix: MixId


@dataclass(frozen=True)
class TapRule:
    """While `when` holds, the card is tapped each time it can start, and a line of the mix has all of the hands. Only for the opening's
    cards (ruling 462). On a store it holds at `level` too, as main's do."""

    when: StoreLevel | StoreShares | NeedIs
    card: CardId


type Rule = MixRule | TapRule


@dataclass(frozen=True)
class QueuedTap:
    """The card is tapped each time it can start, until `until` of its stages are done in all. One card may stand in the queue several
    times, each entry with one more than the one before."""

    card: CardId
    until: int


@dataclass(frozen=True)
class StoreAt:
    """The store holds `level` or more. Engine units."""

    store: StoreId
    level: int


@dataclass(frozen=True)
class StoreShare:
    """The store holds that part of what it has room for now, in whole things. Basis points."""

    store: StoreId
    share_bp: int


@dataclass(frozen=True)
class SkillAt:
    """The player's skill is at `level` or past it, as the screen counts levels."""

    skill: SkillId
    level: int


type Until = StoreAt | StoreShare | SkillAt


@dataclass(frozen=True)
class QueuedMix:
    """The mix runs over the player's own until `until` holds."""

    mix: MixId
    until: Until


@dataclass(frozen=True)
class QueuedRun:
    """A line of the mix is run once: it has all of the hands until `done` comes to the card's `work_hh`."""

    card: CardId
    done: int = 0
    """In thousandths of a hand-second. The game counts it, and what an action says of it is not read."""


type Queued = QueuedTap | QueuedMix | QueuedRun


@dataclass(frozen=True)
class Day:
    """One person's or crew's time. `active` is the player's choice; a rule's mix over it is worked out, never saved."""

    active: MixId | None
    rules: tuple[Rule, ...] = ()
    on: tuple[int, ...] = ()
    """The positions in `rules` of the rules on a store that are latched on."""
    tap: CardId | None = None
    """The opening's card that was tapped, or the line that a rule or an entry of the queue runs. It has all of the hands until its bar is full."""
    bars: Mapping[CardId, int] = field(default_factory=dict[CardId, int])
    """What is done of the bar of each line that a rule began and no entry of the queue counts, in thousandths of a hand-second."""
    slowed: tuple[CardId, frozenset[StateId]] | None = None
    """The tap, and the needs that slowed the hands as it began: it runs at that pace to its end, as on main."""
    made: tuple[int, ...] = ()
    """The positions in `rules` of those the player made. Whatever else puts a rule in leaves it out of here."""
