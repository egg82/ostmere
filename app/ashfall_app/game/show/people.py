"""The people's pages of the Book (SC52): what is known of each, what they asked and how it was answered, and the days they spoke."""
from collections.abc import Iterator, Mapping

from ...design.ids import PLAYER, PersonId, person_slot
from ...design.records import Line
from ...design.saying.versions import versions
from ...engine.core.ids import LineKey
from ...story.state import Said
from ..views.book import PageView
from ..town.met import in_order
from .desk import Desk
from .questions import decided
from .said import all_spoken, called

PAGE = "person_"


def said_page(day: int) -> str:
    """The id of the page of what was said on `day`, as the calendar counts days."""
    return f"said_{day}"


def people(d: Desk) -> Iterator[PageView]:
    """One for each person met who has something on it, once the scene they are first in has been read, in the order met. It is new until it is read, and again when what is known of them changes:
    an answer is the player's own, and a day they spoke is no news."""
    for person in in_order(d.real.page, d.met_before, d.catalogue):
        name = called(d, person, d.facts) if person in d.met_before and person in d.catalogue.people and person != PLAYER else ""
        if not name:
            continue
        known, looked = _known(d, person), d.real.page.looked
        lines = all_spoken(d, (Said(line.id, d.text(line), 0) for line in known))
        was = looked.known.get(person, ())
        gone = (d.words.own["state:page_lost"].replace("{person}", name),) if _lost(d, was, known) else ()
        asked, days = tuple(decided(d, person)), tuple(said_page(day) for day in d.real.page.spoke.get(person, ()))
        if lines or gone or asked or days:
            new = f"{PAGE}{person}" not in looked.read or was != tuple(line.id for line in known)
            yield PageView(f"{PAGE}{person}", name, new, lines, person, None, gone, asked, days)


def _known(d: Desk, person: PersonId) -> tuple[Line, ...]:
    return tuple(line for line in versions(d.catalogue, person_slot(person), d.facts) if line.text)


def _lost(d: Desk, was: tuple[LineKey, ...], known: tuple[Line, ...]) -> bool:
    """Something that was there when the page was last read has no version that holds."""
    there = {line.seq for line in known}
    return any(key in d.words.seats and d.words.seats[key][1] not in there for key in was)


def known_now(d: Desk, pages: frozenset[str]) -> Mapping[PersonId, tuple[LineKey, ...]]:
    """What those of `pages` that are people's say of them, to be kept as it was read."""
    return {who: tuple(line.id for line in _known(d, who)) for page in pages if page.startswith(PAGE) and (who := PersonId(page.removeprefix(PAGE))) in d.catalogue.people}
