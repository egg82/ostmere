"""Places with a page of their own, and what is new to the player (SC3, SC32)."""
from dataclasses import replace

from ...design.ids import PLAYER, PlaceId
from ..drawn import Picture, PlaceView
from ...design.evaluate import first
from ...design.sides import words
from ..told import OpenView
from ..town import picture, town_light
from ..town.now import now_of
from ..work import ScreenKind, ScreenView
from .desk import Desk

TOWN = PlaceId("town")


def places(d: Desk) -> tuple[PlaceView, ...]:
    looked = d.real.page.looked.places
    pages = [PlaceId(s.id) for s in d.words.pages if d.facts.holds(s.when)]
    return tuple(PlaceView(p, p not in looked, None, None, (), None, ()) for p in dict.fromkeys(pages))


def town_picture(d: Desk) -> Picture | None:
    """The town as it was before any scene nobody has read, in the light of the story's clock, or the opening's first dark. Somebody whom the roster doesn't count in
    town is left out, for the player may not have met them: that is also whoever works elsewhere by day and sleeps in town."""
    got = picture(d.catalogue, d.facts, TOWN, town_light(d.catalogue, d.facts, d.save.calendar, d.save.economy.time), now_of(d.catalogue, d.save.story, d.at))
    if got is None:
        return None
    here = {p for p, cases in d.catalogue.people.items() if p == PLAYER or first(cases, d.facts.holds)}
    return replace(got, figures=tuple(f for f in got.figures if f.person in here))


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
