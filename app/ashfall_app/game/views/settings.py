"""What a view says of a card's settings, and what each option costs to pick."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from ...design.ids import PlaceId, StateId
from ...engine.core.ids import StoreId
from ..actions import Refusal


@dataclass(frozen=True)
class OptionCost:
    cost: tuple[tuple[StoreId, int, int], ...]
    """Each store with what it costs and what the player has."""
    refusal: Refusal | None


@dataclass(frozen=True)
class SettingView:
    """One setting, on its place's row where a card has one for each place (SC30)."""

    state: StateId
    place: PlaceId | None
    now: str
    """The id of the option in force."""
    options: tuple[tuple[str, str, str | None], ...]
    """Each value written as text, its name, and what it changes, in words. None: the sheets don't say."""
    counts_from: str | None
    costs: Mapping[str, OptionCost] = field(default_factory=dict[str, OptionCost])
    """By option, for one that costs something to pick."""
