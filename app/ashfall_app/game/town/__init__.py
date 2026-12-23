"""The town picture: what is in each picture and who stands where, from the catalogue, the facts and the clock. Pure.
`picture` is the way in."""
import re
from collections.abc import Collection
from ...design.catalogue import Catalogue
from ...design.conditions import Facts
from ...design.evaluate import first
from ...design.ids import PersonId, PlaceId
from ...design.records import Screen
from ...design.sides import words
from ...economy.plan import NIGHTFALL
from ..calendar import DAY, Calendar, next_dawn
from ..drawn import Light, Picture
from .figures import seated, standing
from .pieces import pieces

_SIZE = re.compile(r"(\d+) x (\d+)(;.*)?")
"""`size` in pictures.jsonl. The map's says it has none of its own."""


def light_at(calendar: Calendar, at: int) -> Light:
    """The light between scenes (screen.md, ruling 6): day from a dawn to nightfall, night from then to the next."""
    return Light.DAY if (at - next_dawn(calendar)) % DAY < NIGHTFALL else Light.NIGHT


def _said(value: object, facts: Facts) -> str | None:
    """A word of a page, which may be a list read first match first."""
    return first(words(value), facts.holds)


def _of(catalogue: Catalogue, kind: str) -> list[Screen]:
    return [s for s in catalogue.screens if s.kind == kind]


def town_name(catalogue: Catalogue, facts: Facts) -> str:
    """What the story calls the town by now (SC71): the `name` of the town's page."""
    name = next((_said(p.fields["name"], facts) for p in _of(catalogue, "pages") if p.id == "town"), None)
    if name is None:
        raise ValueError("the town's page has no name")
    return name


def drawn(catalogue: Catalogue, facts: Facts, name: str, light: Light, scene: Collection[PersonId] = ()) -> Picture | None:
    """One picture by its own name, such as a scene's backdrop. None: the sheets give it no size in pixels, or don't have it."""
    record = next((p for p in _of(catalogue, "pictures") if p.id == name), None)
    size = _SIZE.fullmatch(str(record.fields["size"])) if record else None
    if size is None:
        return None
    side = "day" if light in (Light.MORNING, Light.DAY) else "night"
    spots = _of(catalogue, "spots")
    everyone = standing(dict(catalogue.people), facts, side, _of(catalogue, "people"), spots, _of(catalogue, "poses"))
    page = next((p for p in _of(catalogue, "pages") if _said(p.fields["picture"], facts) == name), None)
    return Picture(name, "" if page is None else _said(page.fields["name"], facts) or "", int(size[1]), int(size[2]), light,
                   pieces(facts, name, side, _of(catalogue, "scene"), spots),
                   seated(everyone, name, scene, spots).figures, None)


def picture(catalogue: Catalogue, facts: Facts, page: PlaceId, light: Light,
            scene: Collection[PersonId] = ()) -> Picture | None:
    """The picture of a place's page. None: there is no such page, or it hasn't opened. `light` is the playing scene's, or
    else `light_at`'s; `scene` is who is in that scene."""
    record = next((p for p in _of(catalogue, "pages") if p.id == page), None)
    if record is None or not facts.holds(record.when):
        return None
    name = _said(record.fields["picture"], facts)
    return None if name is None else drawn(catalogue, facts, name, light, scene)
