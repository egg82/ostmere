"""Places with a page of their own, and what is new to the player (SC3, SC32)."""
from collections.abc import Mapping
from dataclasses import replace

from ....design.cards import Card
from ....design.evaluate import first
from ....design.ids import PlaceId
from ....design.opening.opens import PagePart
from ....design.sides import words
from ...drawn import Picture, PlaceView
from ...screen import RaidView
from ...told import OpenView
from ...work import ScreenKind, ScreenView
from ....story.lines import fill
from ..desk import TOWN, Desk
from .carts import picker
from .done import done
from .raid import POST, forecast


def places(d: Desk) -> tuple[PlaceView, ...]:
    looked = d.real.page.looked.places
    pasts = _pasts(d)
    return tuple(PlaceView(p, p not in looked, d.town_picture if p == TOWN else _picture(d, p),
                           _said(d, p, "reached"), _standing(d, p), _said(d, p, "became"), pasts.get(p, ()))
                 for p in opened_pages(d))


def _pasts(d: Desk) -> Mapping[PlaceId, tuple[str, ...]]:
    """The names of the jobs finished at each place, each once, oldest first. The town has none: a job anywhere in it says
    `town`, and it is never finished."""
    since, out = d.save.story.since, dict[PlaceId, tuple[str, ...]]()

    def when(one: tuple[Card, str]) -> tuple[int, int]:
        at = since.get(one[0].id)
        return (at.dawn, at.visited) if at else (-1, -1)

    for card, name in sorted(done(d), key=when):
        if card.place != TOWN:
            out[card.place] = (*out.get(card.place, ()), name)
    return {place: tuple(dict.fromkeys(names)) for place, names in out.items()}


def _picture(d: Desk, place: PlaceId) -> Picture | None:
    """Without whoever hasn't been met: only the town's picture meets those it draws (ruling 521), and nobody else is named."""
    there = d.picture_of(place)
    return there and replace(there, figures=tuple(f for f in there.figures if f.person in d.met))


def opened_pages(d: Desk) -> dict[PlaceId, None]:
    """The places that have a page now, each once, in the records' order."""
    return dict.fromkeys(PlaceId(s.id) for s in d.words.pages if d.facts.holds(s.when))


def screens(d: Desk) -> tuple[ScreenView, ...]:
    """Those the first day has, the map and the rules once their records open them. No field in the sheets says which record opens
    each of the others."""
    looked, ruled = d.real.page.looked.screens, d.catalogue.opens.parts.get(PagePart.RULES)
    rules = not d.first_day or ruled is not None and d.facts.holds(ruled)
    there = any(d.facts.holds(s.when) for s in d.words.map_opens)
    kinds = (ScreenKind.WORK, ScreenKind.TOWN, *((ScreenKind.MAP,) if there else ()), *((ScreenKind.RULES,) if rules else ()), ScreenKind.BOOK)
    return tuple(ScreenView(s, s.value not in looked) for s in kinds)


def opened(d: Desk) -> OpenView | None:
    if not d.first_day:
        return None
    parts, skills = d.catalogue.opens.parts, d.catalogue.opens.skills
    return OpenView(tuple(p for p, when in parts.items() if d.facts.holds(when)), tuple(s for s, when in skills.items() if d.facts.holds(when)))


def page_name(d: Desk, place: str) -> str | None:
    """None: no page of it has opened."""
    return _said(d, place, "name")


def _said(d: Desk, place: str, key: str) -> str | None:
    """Several records can name one place. The latest that holds and has `key` is what is said of it now."""
    return next((first(words(s.fields[key]), d.facts.holds) for s in reversed(d.words.pages)
                 if s.id == place and s.fields.get(key) and d.facts.holds(s.when)), None)


def _standing(d: Desk, page: str) -> tuple[str, ...]:
    """The words that stand on a page: a place's id, or `road:<place>`."""
    return tuple(fill(d.work, line) for when, line in d.words.standing.get(page, ()) if d.facts.holds(when))


def roads(d: Desk, there: tuple[PlaceView, ...]) -> tuple[RaidView, ...]:
    """The roads with words standing on their page, a next raid to tell of or the carts to pick."""
    out = list[RaidView]()
    for p in there:
        stood = _standing(d, f"road:{p.place}")
        setting = picker(d) if p.place == POST else None
        if raid := forecast(d, p.place, stood):
            out.append(replace(raid, setting=setting))
        elif stood or setting:
            out.append(RaidView(p.place, None, (), (), (), stood, False, setting=setting))
    return tuple(out)
