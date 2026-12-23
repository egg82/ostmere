"""Places with a page of their own, and what is new to the player (SC3, SC32)."""
from ...design.ids import PlaceId
from ..drawn import PlaceView
from ...design.evaluate import first
from ...design.sides import words
from ..told import OpenView
from ..work import ScreenKind, ScreenView
from .desk import Desk

TOWN = PlaceId("town")


def places(d: Desk) -> tuple[PlaceView, ...]:
    looked = d.real.page.looked.places
    pages = [PlaceId(s.id) for s in d.words.pages if d.facts.holds(s.when)]
    return tuple(PlaceView(p, p not in looked, None, None, (), None, ()) for p in dict.fromkeys(pages))


def screens(d: Desk) -> tuple[ScreenView, ...]:
    """Those the first day has. No field in the sheets says which record opens each of the others."""
    looked = d.real.page.looked.screens
    return tuple(ScreenView(s, s.value not in looked) for s in (ScreenKind.WORK, ScreenKind.TOWN, ScreenKind.BOOK))


def opened(d: Desk) -> OpenView | None:
    if not d.first_day:
        return None
    parts, skills = d.catalogue.opens.parts, d.catalogue.opens.skills
    return OpenView(tuple(p for p, when in parts.items() if d.facts.holds(when)), tuple(s for s, when in skills.items() if d.facts.holds(when)))


def page_name(d: Desk, place: str) -> str | None:
    """Several records can name one place. The latest that holds is its name now. None: no page of it has opened."""
    return next((first(words(s.fields["name"]), d.facts.holds) for s in reversed(d.words.pages) if s.id == place and d.facts.holds(s.when)), None)
