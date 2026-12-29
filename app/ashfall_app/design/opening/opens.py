"""What of the page opens bit by bit in the opening. From the stretch after it on, all of it is there."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ...engine.core.ids import SkillId, StoreId
from ..conditions import Condition


class PagePart(Enum):
    """A part of the page, by the id of the opening's `screen` record that says when it opens."""

    BOOK = "book"
    MIX = "mix"
    RING = "ring"
    LEDGER = "ledger"
    CRAFT = "craft"
    RULES = "keeps_going"


@dataclass(frozen=True)
class Opens:
    """In the order they are drawn. A store or a skill of the opening with no record never shows while it lasts."""

    parts: Mapping[PagePart, Condition] = field(default_factory=dict[PagePart, Condition])
    stores: Mapping[StoreId, Condition] = field(default_factory=dict[StoreId, Condition])
    skills: Mapping[SkillId, Condition] = field(default_factory=dict[SkillId, Condition])
