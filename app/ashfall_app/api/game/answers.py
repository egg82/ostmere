"""What the server answers. `kind` says which."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ...game.actions import Why
from ..error_models import ErrorCode
from .around import Landing
from .base import At, Id, Rate, Wire, Words
from .day.days import DayBar, Waste
from .next.rows import MixGoal
from .picture import Picture
from .view import View, Word
from .words import Chapter, DayLine
from .work import Block, Kept, Party


class Shown(Wire):
    """The save as it is now. After an action, with that action in it."""

    kind: Literal["view"]
    view: View


class Glance(Wire):
    """The front page's line for the account's game."""

    town: Words
    goal_text: Words | None


class Refused(Wire):
    """Nothing of the request was applied."""

    kind: Literal["refused"]
    why: Why
    blocked: Block | None
    """The written reason or what is short, for `greyed` and `short`."""
    cannot_go: list[Kept]
    """For `left_out` and `busy`."""
    view: View | None
    """The save as it is now, for `stale`: draw it. Null for every other reason."""


class CatchingUp(Wire):
    """The game is still working through the time away. The town is drawn as it was, with no number in it, and nothing was applied.
    Ask again at once."""

    kind: Literal["catching_up"]
    town: Words
    picture: Picture | None
    """Null: there is no drawing of it."""
    reached_at: At
    until_at: At
    own_words: list[Word]
    """What the page says meanwhile: there may be no view yet to have them from."""


class BookShown(Wire):
    """The Book's words, whole. It has no request body and changes nothing."""

    kind: Literal["book"]
    revision: Id
    """View.book.revision of the save these words are from."""
    chapters: list[Chapter]
    """The parts that have opened, in order."""


class DayShown(Wire):
    """What was said on one day (SC52), in the order it was said and in its words. It changes nothing."""

    kind: Literal["day"]
    page_id: Id
    said: list[DayLine]


class Problem(BaseModel):
    """The body of every status over 400: nothing was applied. The old game's page is sent more fields, which are null here."""

    code: ErrorCode
    message: Words
    """For a developer's console, never shown to the player."""


class PartyShown(Wire):
    kind: Literal["party"]
    party: Party


class StoreAfter(Wire):
    store: Id
    rate: Rate
    """As it begins."""
    day_rate: Rate | None
    """The average over the look, where `fills_at` or `empties_at` lies past it and goes by it (SC40). None: no time goes by it."""
    fills_at: At | None
    empties_at: At | None


class RowFull(Wire):
    """The cards of one row whose store would be full."""

    owner: Id
    full: list[Waste]


class SkillAhead(Wire):
    skill: Id
    name: Words
    level: int
    """The next one."""
    now_at: At | None
    """When it comes as things stand. None: never."""
    then_at: At | None
    """When it comes as edited. None: never."""


class MixName(Wire):
    mix: Id
    name: Words


class Preview(Wire):
    """How things would stand. The stores are those in the view, in the same order."""

    kind: Literal["preview"]
    until_at: At
    """How far ahead it looked."""
    whole: bool
    """It looked as far as it ever does, so what isn't in it never comes. False: it was cut short."""
    stores_after: list[StoreAfter]
    landings: list[Landing]
    bar: DayBar
    rows_full: list[RowFull]
    """What would be wasted, for every row that wastes anything. A row that isn't here wastes nothing."""
    goals: list[MixGoal]
    """What the player's own mix comes to with no rule, tap or queue over it, at the rates it begins with. One that never lands isn't here."""
    skill_levels: list[SkillAhead]
    """Each skill that the player's mix raises as things stand or as edited, but none at its top."""
    mix_names: list[MixName]
    """Every mix of the copy, a new one too, by the name it would go by."""


class When(Wire):
    lands_at: At | None
    """When the card is done. None: not as far as it looked, or ever."""
    until_at: At
    """How far ahead it looked."""


class Times(Wire):
    kind: Literal["times"]
    whens: list[When | None]
    """One for each action of the request, in its order. None: its time can't be told."""


type Reply = Annotated[Shown | Refused | CatchingUp, Field(discriminator="kind")]
type PartyReply = Annotated[PartyShown | Refused | CatchingUp, Field(discriminator="kind")]
type BookReply = Annotated[BookShown | CatchingUp, Field(discriminator="kind")]
type PreviewReply = Annotated[Preview | Refused | CatchingUp, Field(discriminator="kind")]
type TimesReply = Annotated[Times | Refused | CatchingUp, Field(discriminator="kind")]
