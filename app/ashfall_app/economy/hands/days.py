"""How one person's or crew's time is saved: the mixes, the rules over them and the tap that has the hands."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction

from ...design.ids import EffectId, StateId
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
    """While `when` holds, the card is tapped each time it can start, and a line of the mix has all of the hands. On anybody's day but the
    player's it is such a line, worked as a mix of it alone is, and whoever can't do it goes on with the day's next rule or mix. On a store it holds at `at` too, as main's do."""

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
    """The card has the player's hands `times` times: for a step of a build, or for a whole bar that a tap fills in one go (SC75)."""

    card: CardId
    times: int = field(default=1, kw_only=True)
    """How often it is still to be done, with the one under way."""
    began: int | None = field(default=None, kw_only=True)
    """The stage that its own step under way is in. None: it waits, whoever else is on the card. The game's own, as a run's `done` is."""
    answered: bool = field(default=False, kw_only=True)
    """An answer picked it, so the player can't move it or take it out (SC81)."""
    before_rules: bool = field(default=False, kw_only=True)
    """It waits in the one place before the rules, that a tap takes while a rule has the hands (914). None is there once it starts."""
    rule_first: bool = field(default=False, kw_only=True)
    """It waits there since another tap's round was under way: the rule has a round before it. On an entry with no such place: a rule's round
    of the job was under way as it was added, and that one is none of its times (952)."""
    taps: int = field(default=0, kw_only=True)
    """How many of its times the player tapped for, which are its first. "Add to Next" put in the others. The game's own."""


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
    """A line of the mix is run `times` times: it has all of the hands until `done` comes to its round, and then one is taken off."""

    card: CardId
    done: int = 0
    """In thousandths of a hand-second. The game counts it, and what an action says of it is not read."""
    of: int = 0
    """The round as it was when it began, for a line of a later stretch: its length goes by the line's rate, which may change (854)."""
    times: int = field(default=1, kw_only=True)
    """As a QueuedTap's."""
    before_rules: bool = field(default=False, kw_only=True)
    """As a QueuedTap's, and so are `rule_first` and `taps`."""
    rule_first: bool = field(default=False, kw_only=True)
    taps: int = field(default=0, kw_only=True)


@dataclass(frozen=True)
class QueuedHours:
    """The hours that an answer costs (SC81), worked a step at a time. Its claim in Economy.claims holds what is done of it."""

    source: EffectId
    since: int
    """With `source`, which claim: when it was owed."""
    to: int | None = field(default=None, kw_only=True)
    """Where the step under way ends, in thousandths of a hand-second. None: it waits."""


type Queued = QueuedTap | QueuedMix | QueuedRun | QueuedHours


def one_off(queue: tuple[Queued, ...], n: int, by: int = 1) -> tuple[Queued, ...]:
    """With so many done of the entry at `n`, which waits again, or is gone with its last."""
    entry = queue[n]
    if isinstance(entry, QueuedMix | QueuedHours) or entry.times <= by:
        return (*queue[:n], *queue[n + 1:])
    times, taps = entry.times - by, max(0, entry.taps - by)
    less = (replace(entry, times=times, taps=taps, began=None) if isinstance(entry, QueuedTap)
            else replace(entry, times=times, taps=taps, done=0, of=0))
    return (*queue[:n], less, *queue[n + 1:])


def in_next(queue: tuple[Queued, ...], card: CardId) -> int:
    """How often it is in the queue in all, with the one under way."""
    return sum(entry.times for entry in queue if isinstance(entry, QueuedTap | QueuedRun) and entry.card == card)


def credited(queue: tuple[Queued, ...], day: "Day", card: CardId) -> tuple[Queued, ...]:
    """The queue once a round or a step that a rule had of the card is over. It is the entry's too where one asks for the job and stood as it
    started (952), and its count goes down (951). One before the rules has its own round after this one (914). A round of an entry's own is
    counted where it ends."""
    asks = [entry for entry in queue if isinstance(entry, QueuedTap | QueuedRun) and entry.card == card and not entry.before_rules]
    if not asks or begun(queue, card) is not None:
        return queue
    if any(entry.rule_first for entry in asks):
        return tuple(replace(entry, rule_first=False) if isinstance(entry, QueuedTap | QueuedRun) and entry in asks else entry for entry in queue)
    ruled = any(isinstance(rule, TapRule) and rule.card == card for rule in day.rules)
    return one_off(queue, queue.index(asks[0])) if ruled else queue


def placed(queue: tuple[Queued, ...]) -> int | None:
    """Where the entry is that has the place before the rules."""
    return next((n for n, entry in enumerate(queue) if isinstance(entry, QueuedTap | QueuedRun) and entry.before_rules), None)


def same_job(a: Queued, b: Queued) -> bool:
    """One entry could have both, but for what an answer picked."""
    if isinstance(a, QueuedMix | QueuedHours) or isinstance(b, QueuedMix | QueuedHours):
        return a == b
    return type(a) is type(b) and a.card == b.card


def begun(queue: tuple[Queued, ...], card: CardId) -> int | None:
    """The place of the entry whose own step of that card is under way."""
    return next((n for n, entry in enumerate(queue) if isinstance(entry, QueuedTap) and entry.card == card and entry.began is not None), None)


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
    slower: int = 0
    """What the town's needs slowed that tap by as it began, in thousandths of a percent."""
    step: tuple[CardId, int] | None = None
    """The tapped build, and what is done of its stage where this tap ends, in thousandths of a hand-second (settling/notch.py)."""
    made: tuple[int, ...] = ()
    """The positions in `rules` of those the player made. Whatever else puts a rule in leaves it out of here."""
    and_on: tuple[int, ...] = ()
    """As `on`, of each rule's `and_when`. A rule holds by both: ask mixes.rule_holds."""
    given: bool = False
    """The story put `active` on it, and the player has neither saved that mix since nor chosen one (EN81): ask mixes.set_by_player."""
    own: MixId | None = None
    """The mix of their own that they left for a town mix or a crew, so that one press puts them back on it. The economy never reads it."""


UNSET = Day(None)


def parts_in(mixes: Mapping[MixId, tuple[CardShare | MixShare, ...]], mix: MixId | None, of: Fraction,
             inside: tuple[MixId, ...]) -> list[tuple[CardId, Fraction]]:
    if mix is None or mix in inside:
        return []
    out = list[tuple[CardId, Fraction]]()
    for part in mixes.get(mix, ()):
        share = of * Fraction(part.share_bp, 10_000)
        out += [(part.card, share)] if isinstance(part, CardShare) else parts_in(mixes, part.mix, share, (*inside, mix))
    return out


def stores_on(day: Day, n: int) -> bool:
    """Every store that the rule waits on has set it off. A need or a season among them isn't asked."""
    rule = day.rules[n]
    return (n in day.on or not isinstance(rule.when, OnStore)) and (n in day.and_on or not isinstance(rule.and_when, OnStore))


def only(day: Day, kept: Sequence[int]) -> Day:
    """The day with the rules at those positions alone, and all that it knows of each by its position."""
    def places(of: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(new for new, old in enumerate(kept) if old in of)
    return replace(day, rules=tuple(day.rules[n] for n in kept), on=places(day.on), and_on=places(day.and_on), made=places(day.made))
