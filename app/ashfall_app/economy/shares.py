"""What everything that fills or draws on a store gets while the rates hold still (EN35, EN55, EN57, EN124). One table: the rate
of a store is the sum of its lines, and the screen lists those same lines."""
from collections.abc import Iterable, Mapping, Sequence, Set
from dataclasses import dataclass, field
from fractions import Fraction
from functools import cached_property

from ..design.ids import ConsumerId, EffectId, PersonId
from ..engine.core.ids import CardId, StoreId

type Source = EffectId | CardId | ConsumerId
type Amounts = tuple[tuple[StoreId, Fraction], ...]
NONE = Fraction(0)
WHOLE = Fraction(1)


def shared_over(shares: Sequence[int], total: int) -> list[int]:
    """The shares made to come to `total`, in proportion, the first of them taking what doesn't divide. All nothing stays nothing."""
    whole = sum(shares)
    if not whole:
        return list(shares)
    given = [share * total // whole for share in shares]
    spare = total - sum(given)
    return [share + (n < spare) for n, share in enumerate(given)]


def alike(cards: Iterable[CardId]) -> tuple[Mapping[CardId, Fraction], ...]:
    which = tuple(cards)
    return ({card: Fraction(1, len(which)) for card in which},) if which else ()


def without(plans: tuple[Mapping[CardId, Fraction], ...], off: Set[CardId]) -> tuple[Mapping[CardId, Fraction], ...]:
    """What a hurt keeps them from has its share go to the rest of the same mix."""
    out: list[Mapping[CardId, Fraction]] = []
    for plan in plans:
        kept = {card: share for card, share in plan.items() if card not in off}
        if kept and (left := sum(kept.values(), NONE)):
            out.append(plan if len(kept) == len(plan) else {card: share * sum(plan.values(), NONE) / left for card, share in kept.items()})
    return tuple(out)


@dataclass(frozen=True)
class Use:
    """One thing that fills or draws on stores, in items an hour at its full pace. What takes something and makes something slows
    as a whole. It is the first of `makes` that a full store slows it by; the rest only come with it."""

    source: Source
    takes: Amounts = ()
    makes: Amounts = ()
    worked: bool = False
    """A card. Its amounts are for each hand-hour, and how many of those it has comes from the workers."""
    spares: bool = False
    """What it makes is what other needs don't ask for, and nothing that comes in."""
    carries: tuple[StoreId, StoreId] | None = None
    """What it brings out of a heap, and the heap."""
    wastes: bool = False
    """No full store slows it, and what there is no room for is lost."""


@dataclass(frozen=True)
class Part:
    """A part of one's day that goes before the shares."""

    source: EffectId
    of_day: Fraction
    card: CardId | None = None
    """The standing card it is worked on. It is then in the first of the worker's plans too."""
    owed: int | None = None
    """Its place in Economy.claims, for hours that are worked off."""
    short: Fraction = NONE
    """What it asks for past the room that the parts before it leave."""


@dataclass(frozen=True)
class Worker:
    """People who all spend their time alike."""

    people: tuple[tuple[PersonId, Fraction], ...]
    """Each with the hand-hours an hour they are good for."""
    plans: tuple[Mapping[CardId, Fraction], ...]
    """What they do, as parts of their time. What the cards of one plan can't use goes to the next, and after the last to nothing. What
    a plan leaves of the whole is idle."""
    claims: tuple[Part, ...] = ()
    """What goes before all of `plans`, which come to no more than these leave."""
    paces: Mapping[CardId, Fraction] = field(default_factory=dict[CardId, Fraction])
    """What an hour of theirs on a card is worth, where that isn't one hand-hour. Plans and places are of their time, hands of its worth."""

    @cached_property
    def whole(self) -> Fraction:
        return sum((n for _, n in self.people), NONE)


def drawn_on(uses: Iterable[Use], workers: Iterable[Worker]) -> frozenset[StoreId]:
    """The stores that something takes from now, or would if there were any: what goes by itself, and the cards that somebody has a share on."""
    on = {card for worker in workers for plan in worker.plans for card, share in plan.items() if share > 0}
    return frozenset(store for use in uses if not use.worked or use.source in on for store, _ in use.takes)


@dataclass(frozen=True)
class Held:
    """How a store stands, as far as the shares go."""

    full: bool = False
    short: bool = False
    """It lives off what comes in."""
    eases: bool = False
    """What takes something to fill it makes only what is used."""
    over: bool = False
    """It holds more than it has room for, as its cap was lowered. Nothing comes in until that is used."""
    wanted_by: tuple[CardId, ...] = ()
    """Open builds that a full store's spare goes to, in equal parts (EN35): all that still want some, or the first started one of them."""
    backing: tuple[Source, StoreId] | None = None
    """What makes up all that a short store can't give, and the store it comes out of (EN124)."""
    parts: Mapping[ConsumerId, int] = field(default_factory=dict[ConsumerId, int])
    """The player's, in basis points. One that isn't named has an equal part of what the named ones leave."""
    first_out: tuple[str, ...] = ()
    """Sources that go without in that order. What an equal part each comes to between them feeds the last named first (EN56, ruling 529)."""
    fed_last: tuple[str, ...] = ()
    """Sources that go without before any other, together."""
    half_to: CardId | None = None
    """The one job that half of all that comes in goes to, while something else draws on the store too (1100)."""
    at_least: bool = False
    """It stands at the least that is kept in it, so that job has no more of the rate than the others leave (limits/floors.py)."""
    left_by: tuple[Source, ...] = ()
    """What draws on it and stands still: lines that work by themselves, for a started job (852), and all of it while the store is under its least."""


@dataclass(frozen=True)
class Line:
    source: Source
    store: StoreId
    want: Fraction
    """Items an hour at its full pace, below 0 for out of the store."""
    gets: Fraction
    """What it comes to now."""


@dataclass(frozen=True)
class Table:
    lines: tuple[Line, ...]
    piles: Mapping[tuple[CardId, StoreId], Fraction]
    """What goes into each open build's pile, items an hour. The same amounts are among `lines`, as the build's draw."""
    wasted: Mapping[Source, Fraction]
    """Hands making what won't fit in a full store (EN55)."""
    hands: Mapping[CardId, Fraction] = field(default_factory=dict[CardId, Fraction])
    """Hand-hours an hour on each card, builds with the rest."""
    each: Mapping[PersonId, Mapping[CardId, Fraction]] = field(default_factory=dict[PersonId, Mapping[CardId, Fraction]])
    """The same, by who gives them."""

    @cached_property
    def rates(self) -> Mapping[StoreId, Fraction]:
        out: dict[StoreId, Fraction] = {}
        for line in self.lines:
            out[line.store] = out.get(line.store, NONE) + line.gets
        return out

    def draws(self, store: StoreId) -> Fraction:
        """What is burned, eaten or used up of a store an hour at full pace, whether or not there is any."""
        return -sum((line.want for line in self.lines if line.store == store and line.want < 0), NONE)


def parted(there: Fraction, wants: Mapping[Source, Fraction], parts: Mapping[ConsumerId, int]) -> dict[Source, Fraction]:
    """`there` in parts, equal ones unless `parts` says. What one doesn't want is parted again between the others."""
    out, open_ = dict.fromkeys(wants, NONE), {s: w for s, w in wants.items() if w > 0}
    weights = _weights(tuple(wants), parts)
    while open_ and there > 0:
        whole = sum((weights[s] for s in open_), NONE)
        share = {s: there * weights[s] / whole if whole else there / len(open_) for s in open_}
        met = [s for s in open_ if open_[s] <= share[s]]
        if not met:
            return out | share
        for s in met:
            out[s] = open_.pop(s)
            there -= out[s]
    return out


def _weights(sources: tuple[Source, ...], parts: Mapping[ConsumerId, int]) -> dict[Source, Fraction]:
    named = {s: Fraction(parts[ConsumerId(s)], 10_000) for s in sources if s in parts}
    rest = len(sources) - len(named)
    left = max(NONE, WHOLE - sum(named.values(), NONE))
    return {s: named[s] if s in named else left / rest if named else WHOLE for s in sources}
