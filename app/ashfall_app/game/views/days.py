"""What a view says of somebody's day."""
from dataclasses import dataclass
from enum import Enum

from ...design.ids import EffectId, PersonId
from ...economy.needs.rules_over import Gone
from ...economy.state import Rule
from ...engine.core.ids import CardId, MixId, StoreId
from ..actions import Refusal


@dataclass(frozen=True)
class Progress:
    """What is done of a bar's work at `since` and how fast it goes on, in thousandths of a second of one person's work."""

    since: int
    done_ms: int
    gain_ms: int
    """A second. 0: it stands."""
    whole_ms: int


@dataclass(frozen=True)
class ClaimView:
    source: EffectId | CardId
    share_bp: int
    fails: bool
    ends: bool
    """Hours owed: worked off."""


class DayKind(Enum):
    PERSON = "person"
    CREW = "crew"
    TOWN_MIX = "town_mix"
    """A crew that the player makes (SC41)."""


@dataclass(frozen=True)
class DayView:
    """The day of one person, crew or town mix that has a row (SC41, SC43)."""

    who: str
    kind: DayKind
    active: MixId | None
    """The player's choice."""
    running: MixId | None
    """What runs now: a rule's mix over it, or the same."""
    rules: tuple[Rule, ...]
    passed: tuple[int, ...]
    """The positions in `rules` of those that hold and are passed over, because what they run can't."""
    on: int | None
    """The position in `rules` of the one that sets what runs now, None where none does."""
    holding: tuple[int, ...]
    """The positions in `rules` of those that hold now, whatever they run."""
    full: tuple[tuple[CardId, StoreId, int], ...]
    """Cards whose store is full, and what each wastes, in engine units a second."""
    job: CardId | None
    """The card that has their hands before their mix does: of the player, one that a tap, a rule or the queue put them on; of anybody
    else, a job they are out on, or one that ends and has every hour of their day (781)."""
    and_waits: tuple[int, ...] = ()
    """The positions in `rules` of those that wait for the second of their two things alone."""
    may_add: tuple[CardId, ...] = ()
    """The crews' jobs that are theirs to take into a mix: for a crew, its own; for anybody else, those of the player's crew, on top
    of every job that no crew has (CardView.crews_job). With either, the jobs that name the row's person and nobody else."""
    person: PersonId | None = None
    """On a crew of one named person: whose day it is."""
    job_parts: tuple[tuple[CardId, int], ...] = ()
    """Of anybody but the player: the lines of their day that aren't their mix's, each with its part in basis points (807, 811): jobs,
    and the work of a crew of several that they are in. None of them comes before the mix."""
    claims: tuple[ClaimView, ...] = ()
    """Of anybody but the player: the claims beside `job` or `job_parts`, each with its own part and not a sum of those before (810)."""
    crew_has: str | None = None
    """The crew of several whose work has them, while their own mix gets no hours: the mix is then nowhere said to be on (811)."""
    mix_has: int | None = None
    """Of anybody but the player: what the mix that is on has of their day, in basis points (814). None: all of it, or no mix."""
    job_has: int | None = None
    """Of anybody but the player: what `job` has of the day beside claims, in basis points (814). None: no job, or no claims."""
    line_waits: tuple[tuple[CardId, Refusal], ...] = ()
    """Of a crew of several and a town mix: its lines that a store holds, each with what it is short of (823)."""
    rules_over: tuple[tuple[int, Gone], ...] = ()
    """The positions in `rules` of those that can never run again, and why."""
    background_on: tuple[int, ...] = ()
    """The positions in `rules` of those that hold and whose background job, which takes no hands, is running by them (1024)."""
    idle: bool = False
    """Nothing in the mix that the player set can run (SC72): of a crew of several and a town mix, for everybody in it."""
    people: tuple[PersonId, ...] = ()
    """Of a crew of several and a town mix: those met who are in it, whether it has them now or a rule of their own does."""
    idle_bp: int | None = None
    """Of a town mix with something set: the part of the day that is set and that no job set in it can take (966), as whoever has the least
    of it has it, since a hurt can leave one of them more. None: nothing is set, or it has nobody's day."""
    own_mix: MixId | None = None
    """The mix of their own that they were moved off, while it exists."""
    day_off: bool = False
    """They have a day off (SC72): of a crew of several and a town mix, everybody in it."""
    cannot: tuple[CardId, ...] = ()
    """While `idle`: the jobs in the mix that runs that nobody whose day it is can ever have, as another's or for want of the skill."""
    kept_out: tuple[CardId, ...] = ()
    """The jobs in the saved mixes, on screen or not, for which no mix that holds one can be put on this day (economy/crews_mixes.py)."""
    under_next: int | None = None
    """Of the player: how many of `rules`, counted from Otherwise, are under Next's row (SC75). None: the day has no such row."""
