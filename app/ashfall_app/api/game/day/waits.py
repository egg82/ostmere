"""What a rule waits on: a store at its two marks, a season, a need, or nothing."""
from typing import Annotated, Literal

from pydantic import Field

from ..base import Id, Share, Units, Wire, Words


class AmountMark(Wire):
    kind: Literal["units"]
    units: Units


class ShareMark(Wire):
    kind: Literal["share"]
    share: Share


type Mark = Annotated[AmountMark | ShareMark, Field(discriminator="kind")]


class OnStore(Wire):
    """Holds once the store is over, or under, `comes_on`, and goes on holding until it is back at `lets_go`; never nearer than one thing past `comes_on`."""

    kind: Literal["store"]
    store: Id
    over: bool
    comes_on: Mark
    lets_go: Mark
    name: Words | None = None
    """The store's, which may not be on screen. Every rule that is shown has it; one that is sent has none."""


class SeasonIs(Wire):
    kind: Literal["season"]
    season_id: Id
    name: Words | None = None
    """The season's, as a store's is: shown with the rule and never sent. Null when shown: the game has no word for it."""


class NeedIs(Wire):
    """Holds while the need does, from its own level to its own end."""

    kind: Literal["need"]
    need: Id
    """As in RuleNeed and Felt."""
    name: Words | None = None
    """The need's, as a season's is: shown with the rule and never sent."""


class Otherwise(Wire):
    """Always holds."""

    kind: Literal["otherwise"]


type When = Annotated[OnStore | SeasonIs | NeedIs | Otherwise, Field(discriminator="kind")]
type AndWhen = Annotated[OnStore | SeasonIs | NeedIs, Field(discriminator="kind")]
