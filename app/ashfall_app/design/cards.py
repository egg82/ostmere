"""Cards as the catalogue holds them. A field's meaning is the one in content/reset/sheets/format.md, "Cards" and "Crews and
the season's bill"; only what the compiled form changes is said here."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction

from ..engine.core.ids import CardId, OfferId, SkillId, StoreId
from .conditions import Cases, Condition, Value
from .effects import Effect, PersonTarget, Target, Who
from .evaluate import first
from .ids import ON_THE_ROAD, PLAYER, PLAYER_IS, BillId, CrewId, EffectId, OutcomeId, PersonId, PlaceId, StateId, StretchId
from .parts.town_needs import Meets

type Sets = Mapping[StateId, SetTo | AddTo]


@dataclass(frozen=True)
class SetTo:
    value: Value
    """None clears it."""


@dataclass(frozen=True)
class AddTo:
    by: int


@dataclass(frozen=True)
class Member:
    who: Who | None
    """None is anyone."""
    when: Condition


@dataclass(frozen=True)
class ByParty:
    """People the player picks, or `if_empty` when nobody does. They are out for the whole job."""

    slots: Cases[int]
    least: int
    come: tuple[PersonId, ...]
    """The sheets' `from`, in order."""
    if_empty: tuple[PersonId, ...]
    waits: Condition
    """Nobody goes unsent while it holds. ALWAYS for a card with outcomes, unless its text says otherwise (EN43)."""
    leaves_out: tuple[Member, ...]
    """The card's own, with every state of EN106 already added by the compile step."""
    along: tuple[Member, ...] = ()
    """The sheets' `with`."""
    alone: tuple[PersonId, ...] = ()
    party_of: tuple[CardId, ...] = ()
    held: Condition | None = None
    fill: CrewId | None = None


@dataclass(frozen=True)
class ByCrew:
    """A line in the mix. `crew` is None for anyone."""

    crew: Who | None
    slots: int | None = None
    per: Target | None = None
    """What each `slots` places belong to, so there are that many for each one. None: the places are the card's."""
    along: tuple[Member, ...] = ()


type Doer = ByParty | ByCrew


@dataclass(frozen=True)
class Outcome:
    id: OutcomeId
    when: Condition
    odds: Cases[Fraction]
    sets: Sets
    worst: bool = False
    """A level takes its points off these (ruling 442)."""
    harms: bool = False
    """It hurts, lays up or kills somebody (ruling 457)."""


@dataclass(frozen=True)
class Mark:
    when: Condition
    sets: Sets


@dataclass(frozen=True)
class Setting:
    state: StateId
    values: Cases[tuple[Value, ...]]


class Again(Enum):
    NIGHT = "night"
    TAP = "tap"
    """Never afresh: each stage waits for a tap of its own, and the last, where it has one, ends the card."""


@dataclass(frozen=True)
class EachSeason:
    season: str


@dataclass(frozen=True)
class SaysLeft:
    """While `when` holds, a card says how many are left of what it thins, in the page's own word for it."""

    when: Condition
    word: str


@dataclass(frozen=True)
class Standing:
    """The part only a standing card has. `takes` is for each item of the first thing in `makes`."""

    makes: tuple[tuple[StoreId, Fraction], ...]
    takes: tuple[tuple[StoreId, Fraction], ...]
    by_itself: Fraction | None
    retired_by: Condition | None
    pool: EffectId | None
    share_to: Cases[CardId] = ()
    """Who takes its place once `retired_by` holds. With none, it waits at its place."""
    thins: tuple[tuple[StateId, int], ...] = ()
    """What it counts down and never stops for: one of each for that many it makes, down to none."""
    says_left: SaysLeft | None = None
    out_of: StoreId | None = None
    """The count that the first thing in `makes` is carried out of, one for one (`Catalogue.heaps`)."""
    load: Fraction | None = None
    """How many of the first thing it takes are laid at a time. None: it isn't started by loads."""
    meets: Meets | None = None
    """Stands in place of `makes`."""


@dataclass(frozen=True)
class Card:
    id: CardId
    stretch: StretchId
    place: PlaceId
    when: Condition
    """With the stretch having opened (`Fact.OPENED`) and every later `closes` already joined to it (EN1, EN34)."""
    doer: Doer
    stages: int | None
    """None can be done as often as the player likes, and is what a standing card has."""
    inputs: Cases[Mapping[StoreId, Fraction]]
    """For one stage."""
    work_hh: Cases[Fraction]
    skill: Cases[SkillId | None]
    hours_out: Cases[int] | None
    needs: Mapping[int, Condition]
    """By stage, counted from 1. All the sheet has for one stage are joined."""
    pays: tuple[tuple[Effect, int | None], ...]
    """Each with the one stage that pays it, or None for the last."""
    brings: Mapping[StoreId, Fraction]
    marks: tuple[Mark, ...]
    outcomes: tuple[Outcome, ...]
    odds_known: Condition
    settings: tuple[Setting, ...]
    standing: Standing | None = None
    until: Condition | None = None
    """The card's own `until`, as the sheet has it."""
    again: Again | EachSeason | Condition | None = None
    takes_over: tuple[tuple[Condition, CardId], ...] = ()
    at_dawn: bool = False
    """`lands: light`: nobody works on it, and it is done as the first visit after a night opens."""
    crosses: bool = False
    street: str | None = None
    full_heat: bool = False
    at_once: bool = False
    """Its people are there already: it finishes and rolls as soon as `when` holds, and nobody is sent."""
    at_share: bool = False
    """The player alone works it at the share set for it, and isn't out meanwhile (EN97)."""
    spot: Cases[str] = ()
    """Where in the town its work is done. None for one done away from it, or by nobody."""
    lesson: bool = False
    left: PersonId | None = None
    """Who its crew is where that is a state, and the question that sets it was left."""
    said: Mapping[StoreId, Fraction] = field(default_factory=dict[StoreId, Fraction])
    """What a `pays` with `on: said` hands over, which something else does: only a line reads it."""
    passes: bool = False
    """Its `work_hh` is hours of the clock and no hands: nobody is on it, and `doer` says nothing."""
    glows: bool = False
    """The page marks it until it was first done (economy/hands/glow.py)."""
    practice_hh: Fraction = Fraction(0)
    """Hand-hours towards `skill` beside `work_hh`, once as the card finishes, for the player if they were on it. They take no time."""
    on_tasks: bool = False
    """Nobody can be put on it: it stands on Tasks while it is open, with its text in sight (SC24)."""
    between: EffectId | None = None
    """The rate that says how long after one party left the next goes by itself (EN89). Once it has had its first, it has no last."""
    bars: bool = False
    """It shows the walkers' bars."""
    home_between: bool = False
    """Its party carries its loads: while the next one can't be paid for, they are at home (the targets' "hauler" row)."""
    more_hh: Cases[Fraction] = ()
    """Hand-hours that rates ask of each stage on top of `work_hh`, each while it holds."""

    def work(self, holds: Callable[[Condition], bool]) -> Fraction | None:
        """What a stage asks as things are, None where no case of `work_hh` holds."""
        own = first(self.work_hh, holds)
        return None if own is None else own + sum((case.value for case in self.more_hh if holds(case.when)), Fraction(0))

    @property
    def comes_again(self) -> bool:
        """What it brings is a load that comes again, and no once-only gift (847): it has `again`, or no last stage."""
        return self.again is not None or self.stages is None

    @property
    def keeps_player_out(self) -> bool:
        """Again and again, the player can be out at a light because of it (`story/away.py`, `is_out`)."""
        if not (self.comes_again or self.between is not None):
            return False
        if any(sets.get(PLAYER_IS) == SetTo(ON_THE_ROAD) for sets in (*(m.sets for m in self.marks), *(o.sets for o in self.outcomes))):
            return True
        doer, timed = self.doer, self.hours_out is not None or any(case.value for case in self.work_hh)
        if not isinstance(doer, ByParty) or not timed or self.at_dawn or self.at_once or self.passes:
            return False
        along = (m.who.person for m in doer.along if isinstance(m.who, PersonTarget))
        named = (v for s in self.settings for case in s.values for v in case.value)
        return PLAYER in (*doer.come, *doer.if_empty, *along, *named)


@dataclass(frozen=True)
class Bent:
    """What a person can't do, does slower and does faster, by a card's skill (format.md, `abilities.jsonl`)."""

    cant: tuple[SkillId, ...]
    slow: tuple[SkillId, ...]
    good: tuple[SkillId, ...]
    named: tuple[EffectId, ...] = ()
    """The rates that name the person on a job. Where one acts on a card, the pace isn't added to it."""


@dataclass(frozen=True)
class Crew:
    """One record. A crew is the first that holds, the latest stretch's first."""

    crew: CrewId
    when: Condition
    lead: PersonId | None
    members: tuple[Member, ...]
    size: int | StateId | None
    hold: tuple[PersonId, ...]
    stretch: StretchId
    works: tuple[CardId, ...] = ()
    """Of a crew that no card names: the cards for anyone that are its own while no mix is set for it."""
    open: bool = False
    """The player can move its people, but those in `hold` (format.md, "Crews")."""


class Due(Enum):
    TURN = "turn"
    DAY_10 = "day_10"
    WEEKLY = "weekly"


@dataclass(frozen=True)
class BillLine:
    id: BillId
    price: tuple[EffectId | CardId | OfferId, ...]
    joins: Condition
    leaves: Condition | None
    seasons: frozenset[str]
    pays: frozenset[Due]
    order: int
    sets: Sets
    unpaid_sets: Sets
    off: tuple[EffectId | CardId, ...]
    on: tuple[EffectId, ...]
    holds: tuple[StateId, ...]
    back: Due | OfferId | tuple[EffectId | CardId, ...] | None
    """TURN is the sheets' `pay`: the next payment, whenever that is."""
    after: tuple[CardId, ...] = ()
    """Builds with first call on what the line takes: while one is open, what its pile still wants of a store is set aside."""
    lowers: StateId | None = None
    """A card's setting, its values from the highest down, that goes down to what the stores can pay for. `unpaid_sets` marks that it has,
    until the player moves it or the season ends, and `back` is then what raising it costs."""
