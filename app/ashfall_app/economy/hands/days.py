"""How one person's or crew's time is saved: the mixes, the rules over them and the tap that has the hands."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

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
class AmountMark:
    """Stays where it is as the store grows. Engine units."""

    units: int


@dataclass(frozen=True)
class ShareMark:
    """A part of what the store has room for at that moment. Basis points."""

    share_bp: int


type Mark = AmountMark | ShareMark


@dataclass(frozen=True)
class OnStore:
    """Holds once the store is over, or under, `at`, and goes on holding until it is back at `until`."""

    store: StoreId
    over: bool
    at: Mark
    until: Mark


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


type Waits = OnStore | SeasonIs | NeedIs
type RuleKind = Waits | Otherwise


@dataclass(frozen=True)
class MixRule:
    """While `when` holds, `mix` runs over the owner's own. The first rule that holds and whose mix can run wins."""

    when: RuleKind
    mix: MixId
    and_when: Waits | None = None
    """The rule holds while this does too. Each of the two comes on and lets go by itself."""


@dataclass(frozen=True)
class TapRule:
    """While `when` holds, the card is tapped each time it can start, and a line of the mix has all of the hands. Only for the opening's
    cards (ruling 462). On a store it holds at `at` too, as main's do."""

    when: Waits
    card: CardId
    and_when: Waits | None = None
    """As a MixRule's. One of the two is a store or a need."""


type Rule = MixRule | TapRule


def waits_of(rule: Rule) -> tuple[RuleKind, ...]:
    """What it waits on, one thing or two."""
    return (rule.when,) if rule.and_when is None else (rule.when, rule.and_when)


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
    """A line of the mix is run once: it has all of the hands until `done` comes to its one round."""

    card: CardId
    done: int = 0
    """In thousandths of a hand-second. The game counts it, and what an action says of it is not read."""
    of: int = 0
    """The round as it was when it began, for a line of a later stretch: its length goes by the line's rate, which may change (854)."""


type Queued = QueuedTap | QueuedMix | QueuedRun


@dataclass(frozen=True)
class Day:
    """One person's or crew's time. `active` is the player's choice; a rule's mix over it is worked out, never saved."""

    active: MixId | None
    rules: tuple[Rule, ...] = ()
    on: tuple[int, ...] = ()
    """The positions in `rules` of the rules whose `when` is on a store and latched on."""
    tap: CardId | None = None
    """The opening's card that was tapped, or the line that a rule or an entry of the queue runs. It has all of the hands until its bar is full."""
    bars: Mapping[CardId, int] = field(default_factory=dict[CardId, int])
    """What is done of the bar of each line that a rule began and no entry of the queue counts, in thousandths of a hand-second."""
    slowed: tuple[CardId, frozenset[StateId]] | None = None
    """The tap, and the needs that slowed the hands as it began: it runs at that pace to its end, as on main."""
    made: tuple[int, ...] = ()
    """The positions in `rules` of those the player made. Whatever else puts a rule in leaves it out of here."""
    and_on: tuple[int, ...] = ()
    """As `on`, of each rule's `and_when`. A rule holds by both: ask mixes.rule_holds."""
    ruled: CardId | None = None
    """The line of a later stretch that a rule has all of the hands on. It has begun, so it goes on while there is any room and anything of
    what it takes, where another waits for a whole thing of each."""


def stores_on(day: Day, n: int) -> bool:
    """Every store that the rule waits on has set it off. A need or a season among them isn't asked."""
    rule = day.rules[n]
    return (n in day.on or not isinstance(rule.when, OnStore)) and (n in day.and_on or not isinstance(rule.and_when, OnStore))


def only(day: Day, kept: Sequence[int]) -> Day:
    """The day with the rules at those positions alone, and all that it knows of each by its position."""
    def places(of: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(new for new, old in enumerate(kept) if old in of)
    return replace(day, rules=tuple(day.rules[n] for n in kept), on=places(day.on), and_on=places(day.and_on), made=places(day.made))
