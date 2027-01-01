"""What every wire model of the new game shares. Method: the api-contract-first skill (one schema per resource, one type per
field name).

- A payload holds only what has been said or is on screen. Text comes filled; a name comes beside its id.
- Every string is an Id, a SceneId, Words or a closed enum, so a test can say what each one may hold
  (tests/api/reset/test_nothing_early.py).
- Every field is always sent. Null means what its description says, and never "not known, so 0".
- An unknown field is refused both ways: the server alone builds these and the page alone sends them, so one is a bug."""
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from ...engine.core.units import BP, QUANTITY_SCALE

type Id = Annotated[str, Field(min_length=1, max_length=120, description="An id of something on screen. Never shown to the player.")]
type SceneId = Annotated[str, Field(min_length=1, max_length=120, description="The id of the scene being played. Never shown to the player.")]
type Words = Annotated[str, Field(min_length=1, description="Text for the player, numbers already filled.")]
type Units = Annotated[int, Field(description=f"An amount of a store in engine units: {QUANTITY_SCALE} to one item.")]
type Rate = Annotated[int, Field(description=f"Engine units a second. Times 3600 and divided by {QUANTITY_SCALE}, it is items an hour.")]
type At = Annotated[int, Field(description="A moment, in seconds since the save began.")]
type Seconds = Annotated[int, Field(ge=0, description="A length of time, in seconds.")]
type HandSeconds = Annotated[int, Field(ge=0, description="Work, in seconds of one person's time.")]
type Share = Annotated[int, Field(ge=0, le=BP, description=f"A part in basis points: {BP} is the whole.")]


class Wire(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, use_attribute_docstrings=True)


class Thing(Wire):
    """Something on screen by its id and its name."""

    id: Id
    name: Words


class Counted(Wire):
    """A store that a number is said beside."""

    store: Id
    name: Words
    one: Words | None
    """The store's name for one of it, where its word has a plural."""


class Amount(Counted):
    units: Units
    """Below 0 only for what a scene took out."""


class Gathering(Wire):
    """A store that fills the job's pile while it is short."""

    rate: Rate
    """What comes in to the store and the pile together."""
    enough_at: At | None
    """When the pile and the store will hold what is asked, as things go now. Null: nobody can say."""


class Price(Counted):
    """One line of a price: what it takes and what there is towards it."""

    need_units: Units
    have_units: Units | None
    """None: nobody has counted."""
    laid_units: Units
    """How much of `need_units` was laid by for the job already, so that it doesn't come out of the store. 0 for an answer."""
    gathering: Gathering | None
    """Null: the store isn't short, or none of it goes into the job's pile."""


class Progress(Wire):
    """What is done of a bar's work at `since` and how fast it goes on. The bar is done_ms / whole_ms, and nothing else says it."""

    since: At
    done_ms: int
    """Thousandths of a second of one person's work, as `gain_ms` and `whole_ms` are."""
    gain_ms: int
    """A second. 0: it stands."""
    whole_ms: int


class Motion(Wire):
    """An amount that moves: value + rate * (now - since), held at `limit` once there. The page samples it against the clock."""

    since: At
    value: Units
    rate: Rate
    limit: Units | None
    """Null: nothing stops it."""
