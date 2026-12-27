"""What a view says of somebody's day."""
from dataclasses import dataclass

from ...design.ids import EffectId, PersonId
from ...economy.state import Rule
from ...engine.core.ids import CardId, MixId, StoreId
from ..actions import Refusal


@dataclass(frozen=True)
class ClaimView:
    source: EffectId | CardId
    share_bp: int
    fails: bool


@dataclass(frozen=True)
class DayView:
    """The day of one person or crew that has a row (SC41, SC43)."""

    who: str
    crew: bool
    active: MixId | None
    """The player's choice."""
    running: MixId | None
    """What runs now: a rule's mix over it, or the same."""
    rules: tuple[Rule, ...]
    passed: tuple[int, ...]
    """The positions in `rules` of those that hold and are passed over, because their mix can't run."""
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
    """Of a crew of several: its lines that a store holds, each with what it is short of (823)."""
    jobs_over: tuple[int, ...] = ()
    """The positions in `rules` of those whose job is over for good."""
    idle: bool = False
    """Nothing in the mix that the player set can run (SC72): of a crew of several, for everybody in it."""
