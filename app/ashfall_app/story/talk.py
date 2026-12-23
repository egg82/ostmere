"""The seam for item E9 (EN68, EN72, EN80): chatter, nags, journal pages, notes and raid lines. Until then nobody says any."""
from ..design.ids import PlaceId
from ..engine.core.ids import StoreId
from .reading import Working
from .state import Said


def talk(work: Working, raids: tuple[tuple[PlaceId, StoreId | None, int], ...]) -> tuple[Said, ...]:
    return ()
