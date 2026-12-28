"""The catalogue: every record of content/reset/sheets, compiled, in one file in the image. Nothing else holds content."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from functools import cached_property
from itertools import groupby

from ..engine.core.ids import CardId, LineKey, OfferId, StoreId
from .cards import Bent, BillLine, ByCrew, Card, Crew
from .conditions import Atom, Case, Cases, Condition, Fact, Join, Op, Value, atoms_of
from .effects import CardTarget, Do, Effect, On, Per, StateTarget, StoreTarget
from .parts.worked_out import counted
from .ids import BeatId, EffectId, PersonId, StateId, StretchId, SumId
from .opening.needs import Need
from .opening.opens import Opens
from .parts.carried import Carry, Keeps
from .parts.counted import Heap, StageSince
from .parts.levels import Level, Measures
from .parts.maps import MapSheet
from .parts.town_needs import TownNeed
from .records import Beat, Line, Move, OnInstant, Question, Screen, Slot, StateDef, Stretch
from .sum_language import Node


CATALOGUE_FORMAT = 1
"""Raised when a field comes to mean something else and its type stays the same. codec.py sees any change of type itself."""


class CatalogueError(ValueError):
    """The sheets don't compile, or a file isn't one this build wrote. `problems` has every one found, by record id."""

    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


class Settles(Enum):
    """What the story does once and for all as a condition comes to hold, or no longer does."""

    OPENS = "opens"
    ENDS = "ends"
    PLAYS = "plays"
    ASKS = "asks"
    FIXES = "fixes"


@dataclass(frozen=True)
class Sum:
    """One number a line can say, as a tree the compile step parsed."""

    id: SumId
    body: Node


@dataclass(frozen=True)
class Catalogue:
    """Mappings keep story order: stretch, then file, then line."""

    digest: str
    """Of the sheets it was made from. Kept on a save for reports only: a save never needs the catalogue it was made under."""
    stretches: tuple[Stretch, ...]
    states: Mapping[StateId, StateDef]
    beats: Mapping[BeatId, Beat]
    questions: Mapping[OfferId, Question]
    cards: Mapping[CardId, Card]
    crews: tuple[Crew, ...]
    people: Mapping[PersonId, Cases[bool]]
    """The roster, in the order of people.jsonl that empty places are filled in. True while they are in town: by the state
    that says where they are, or else by their record, the latest stretch's looked at first. With none that holds they aren't."""
    effects: Mapping[EffectId, Effect]
    bill: tuple[BillLine, ...]
    lines: Mapping[Slot | str, tuple[Line, ...]]
    """By where they play, in the order versions are looked at."""
    line_ids: frozenset[LineKey]
    stores: frozenset[StoreId]
    sums: Mapping[SumId, Sum]
    screens: tuple[Screen, ...]
    needs: tuple[Need, ...] = ()
    opens: Opens = Opens()
    carried: tuple[Carry, ...] = ()
    """What a stretch leaves in the save as it ends."""
    edge: StretchId | None = None
    """The last stretch this build opens (EN159). The app gives it as it loads the catalogue. None: all of them."""
    heaps: Mapping[StoreId, Heap] = field(default_factory=dict[StoreId, Heap])
    maps: tuple[MapSheet, ...] = ()
    """In the order they are looked through."""
    awaited: frozenset[CardId] = frozenset()
    """The jobs whose `begun:` something reads, so that the story looks as one of them starts."""
    town_needs: tuple[TownNeed, ...] = ()
    abilities: Mapping[PersonId, Cases[Bent]] = field(default_factory=dict[PersonId, Cases[Bent]])

    @cached_property
    def flags_that_hold(self) -> tuple[StateDef, ...]:
        return tuple(s for s in self.states.values() if s.waits)

    @cached_property
    def behind(self) -> Mapping[StoreId, StoreId]:
        """By store: the heap that a night's need of it comes out of, where there isn't enough at home."""
        return {heap.makes: name for name, heap in self.heaps.items() if heap.makes}

    @cached_property
    def beyond(self) -> frozenset[StretchId]:
        """The stretches after `edge`: none of them opens, whatever its `opens` says."""
        if self.edge is None:
            return frozenset()
        last = next(s.order for s in self.stretches if s.id == self.edge)
        return frozenset(s.id for s in self.stretches if s.order > last)

    @cached_property
    def shown_stores(self) -> frozenset[StoreId]:
        """Those that are stores to the player. A need of their own isn't one: it has a chip of its own and no name."""
        return self.stores - {need.store for need in self.needs}

    @cached_property
    def named_stores(self) -> frozenset[StoreId]:
        """Those that a card names. One with room for one that no card takes or needs only counts that something has happened."""
        ones = {t.store for e in self.effects.values() if e.on is On.CAP and e.op is Do.SET and e.amount == 1
                for t in e.reaches if isinstance(t, StoreTarget)}
        spent = {s for card in self.cards.values() for case in card.inputs for s in case.value}
        spent |= {s for card in self.cards.values() if card.standing for s, _ in card.standing.takes}
        states = (self.states[StateId(a.name)] for card in self.cards.values() for needs in card.needs.values()
                  for a in atoms_of(needs) if a.fact is Fact.STATE)
        spent |= {StoreId(s.level.of) for s in states if s.level and s.level.measures is Measures.STORE}
        return self.shown_stores - (ones - spent)

    @cached_property
    def rounded_up(self) -> frozenset[StoreId]:
        """Those whose count is said rounded up, so that 0 is only said when none is left (ui-words, `rounds`)."""
        return frozenset(StoreId(s.id.removeprefix("item:")) for s in self.screens if s.kind == "ui-words" and s.fields.get("rounds") == "up")

    @cached_property
    def finds(self) -> frozenset[StoreId]:
        """Those that come by a find: no limit, and no rule names one (SC46)."""
        return frozenset(StoreId(s.id.removeprefix("item:")) for s in self.screens if s.kind == "ui-words" and s.fields.get("comes_by") == "find")

    @cached_property
    def heirs(self) -> Mapping[CardId, tuple[Condition, CardId]]:
        """Who gets the share of a card that outlives its stretch, and from when."""
        return {CardId(r.id): (r.until, CardId(r.to)) for r in self.carried if r.keeps is Keeps.OUTLIVES and r.to and r.until}

    @cached_property
    def can_give_way(self) -> tuple[CardId, ...]:
        """The cards whose place another can take."""
        return (*self.heirs, *(c.id for c in self.cards.values() if c.standing and c.standing.share_to))

    @cached_property
    def told_over(self) -> frozenset[CardId]:
        """The jobs whose place another takes as the story goes on, by a scene and by nothing that the player did: their share goes over
        by itself (SC43)."""
        return frozenset(c.id for c in self.cards.values() if c.standing and c.standing.share_to and c.standing.retired_by is not None
                         and all(atom.fact is Fact.SEEN for atom in atoms_of(c.standing.retired_by)))

    @cached_property
    def line_versions(self) -> Mapping[Slot, tuple[tuple[Line, ...], ...]]:
        """Each slot's lines, the versions of one line together (EN71): those of one stretch with one `seq`."""
        return {slot: tuple(tuple(group) for _, group in groupby(self.lines.get(slot, ()), key=lambda x: (x.stretch, x.seq)))
                for slot in Slot}

    @cached_property
    def rules(self) -> Mapping[str, Cases[Value]]:
        """Each worked-out state's rule, behind what makes it hold whatever that says: an unpaid line of the season's bill."""
        held: dict[StateId, Cases[Value]] = {}
        for line in self.bill:
            for state in line.holds:
                held[state] = (*held.get(state, ()), Case[Value](Atom(Fact.UNPAID, str(line.id), Op.TRUE), True))
        return {str(s.id): (*held.get(s.id, ()), *s.rule) for s in self.states.values()
                if s.rule is not None and not counted(s)}

    @cached_property
    def called(self) -> Mapping[str, str]:
        """What ui-words calls each thing, by id."""
        return {s.id: str(s.fields["text"]) for s in self.screens if s.kind == "ui-words"}

    @cached_property
    def counted_from(self) -> Mapping[str, StageSince]:
        """By `game:` name, the stage that its days count from."""
        return {s.id: StageSince.read(s.fields["since"]) for s in self.screens if s.kind == "sum-names" and "since" in s.fields}

    @cached_property
    def dated(self) -> Mapping[CardId, frozenset[int]]:
        """The stages whose day the save keeps, as some name counts from it."""
        out: dict[CardId, frozenset[int]] = {}
        for since in self.counted_from.values():
            for card in since.cards.values():
                out[card] = out.get(card, frozenset()) | {since.stage}
        for effect in self.effects.values():
            if effect.after and (card := effect.after.card) and CardTarget(card) in effect.each:
                stages = self.cards[card].stages
                assert stages is not None, f"{effect.id} waits by the stages of a card that has no last one"
                out[card] = out.get(card, frozenset()) | frozenset(range(1, stages + 1))
        return out

    @cached_property
    def named(self) -> Mapping[str, tuple[Screen, ...]]:
        """The rows that name each person, the latest stretch's first."""
        order = {s.id: s.order for s in self.stretches}
        found: dict[str, list[Screen]] = {}
        for row in sorted((s for s in self.screens if s.kind == "people" and "name" in s.fields), key=lambda s: -order.get(s.stretch, 0)):
            found.setdefault(row.id, []).append(row)
        return {who: tuple(rows) for who, rows in found.items()}

    @cached_property
    def speeds(self) -> tuple[Effect, ...]:
        return tuple(e for e in self.effects.values() if e.on is On.SPEED)

    @cached_property
    def by_hand(self) -> Mapping[CardId, tuple[Effect, ...]]:
        """What each hand-hour on a card makes beside what its own record says, by card."""
        out: dict[CardId, tuple[Effect, ...]] = {}
        for effect in self.effects.values():
            for target in effect.each if effect.per is Per.HAND_HOUR else ():
                if isinstance(target, CardTarget):
                    out[target.card] = (*out.get(target.card, ()), effect)
        return out

    @cached_property
    def hurts(self) -> tuple[Effect, ...]:
        return tuple(e for e in self.effects.values() if e.hurt)

    @cached_property
    def by_hurt(self) -> Mapping[CardId, tuple[Effect, ...]]:
        """What comes with a fresh hurt on each card."""
        out: dict[CardId, tuple[Effect, ...]] = {}
        for effect in self.effects.values():
            for card in effect.cards:
                out[card] = (*out.get(card, ()), effect)
        return out

    @cached_property
    def marks(self) -> Mapping[StateId, PersonId]:
        """Whose lasting mark each flag is (EN107)."""
        return {s.id: s.mark_of for s in self.states.values() if s.mark_of is not None}

    @cached_property
    def left_with(self) -> Mapping[StateId, PersonId]:
        """Whose a lesson is where the question that names its pupil was left: by the state that is its crew."""
        return {card.doer.crew.state: card.left for card in self.cards.values()
                if card.left and isinstance(card.doer, ByCrew) and isinstance(card.doer.crew, StateTarget)}

    @cached_property
    def taken_by(self) -> Mapping[CardId, tuple[Condition, ...]]:
        """When each card is closed by another that takes it over."""
        out: dict[CardId, tuple[Condition, ...]] = {}
        for card in self.cards.values():
            for when, older in card.takes_over:
                out[older] = (*out.get(older, ()), when)
        return out

    @cached_property
    def whens(self) -> Mapping[str, Condition]:
        """What has to hold for each scene to play, a hush included: what `waits:` reads."""
        return {str(b.id): Join(True, (b.when, b.hush)) for b in self.beats.values()}

    @cached_property
    def lands_now(self) -> tuple[Beat, ...]:
        return tuple(b for b in self.beats.values() if isinstance(b.lands, OnInstant))

    @cached_property
    def levels(self) -> Mapping[StateId, Level]:
        """The states that an amount sets."""
        return {s.id: s.level for s in self.states.values() if s.level is not None}

    @cached_property
    def priced_in_points(self) -> frozenset[CardId]:
        return frozenset(t.card for e in self.effects.values() if e.on is On.WORTH and e.unit == "points"
                         for t in e.reaches if isinstance(t, CardTarget))

    @cached_property
    def from_inside(self) -> Mapping[StoreId, Move]:
        """The take of a scene from inside a part of each store that has one, with the rates that say how large the part is."""
        return {m.store: m for beat in self.beats.values() for m in beat.moves if m.inside and m.takes and self.effects.keys() >= {*m.inside}}

    @cached_property
    def settlers(self) -> Mapping[tuple[Settles, str], frozenset[StateId]]:
        """By what of the story can settle for good, the states the game counts whose change can do so. Time stops as one changes, since what
        held for a while and holds no longer would else be missed."""
        whens: dict[tuple[Settles, str], tuple[Condition, ...]] = {(Settles.OPENS, str(s.id)): (s.opens,) for s in self.stretches}
        whens |= {(Settles.ENDS, str(s.id)): (s.ends,) for s in self.stretches}
        whens |= {(Settles.PLAYS, beat): (when,) for beat, when in self.whens.items()}
        whens |= {(Settles.ASKS, str(q.id)): tuple(w for w in (q.when, q.again) if w is not None) for q in self.questions.values()}
        whens |= {(Settles.FIXES, str(s.id)): (s.fixed,) for s in self.states.values() if s.fixed is not None}
        counts = frozenset(s.id for s in self.states.values() if counted(s))
        return {of: counts & self._behind(_states(read) | ({of[1]} if of[0] is Settles.FIXES else set[str]())) for of, read in whens.items()}

    def _behind(self, todo: set[str]) -> set[StateId]:
        """These states and all that their rules read."""
        out = set[StateId]()
        while todo:
            out.add(StateId(name := todo.pop()))
            todo |= _states(case.when for case in self.rules.get(name, ())) - out
        return out

    @cached_property
    def settles_by(self) -> frozenset[StateId]:
        """All that `settlers` has."""
        return frozenset[StateId]().union(*self.settlers.values())


def _states(whens: Iterable[Condition]) -> set[str]:
    return {name for when in whens for fact, name in when.reads if fact is Fact.STATE}
