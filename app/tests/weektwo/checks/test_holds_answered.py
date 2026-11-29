"""Every offer that holds work while it waits (OfferDef.holds, from the promises it `tests`) is answered by each route player
that plays the chapter it shows in. The held work moves only once the offer is answered, so a route that never answers it
stalls until CI's timeout, its stack in `next_event` the only symptom. Every route answers by hand from its chapter's
`arrivals` and `answers` tables (daythree/play/moves.py, sinks.answer_offers); the kind's rule only follows an answer a
route already gave, so it does not stand in for one. Which chapter an offer shows in is read off the day files' `offers`
tables (keys.DAY_FILES). Ids only (CLAUDE.md, "Never spoil the owner")."""
import tomllib
from collections.abc import Callable
from dataclasses import replace

from tests.daythree.play.chapter import Later
from tests.daythree.play.content import rules3
from tests.weektwo import keys, routes

ROUTE_NAMES = sorted({*routes.PUSH_ROUTES, *routes.REPORT_ROUTES})
Own = Callable[[str, str], tuple[Later, ...]]


def holding() -> dict[str, tuple[str, ...]]:
    return {str(o.id): tuple(map(str, o.holds)) for o in rules3().offers if o.holds}


def shown_in(offer: str) -> list[str]:
    """The chapters whose day files declare `offer`."""
    found: list[str] = []
    for chapter, names in keys.DAY_FILES.items():
        for name in names:
            with open(keys.APP / keys.OPENING / keys.DAYS / f"{name}.toml", "rb") as f:
                if any(o["id"] == offer for o in tomllib.load(f).get("offers", ())):
                    found.append(chapter)
    return found


def own_laters(chapter: str, route: str) -> tuple[Later, ...]:
    """The chapters a route plays for `chapter` alone: week one's four for "week1", else the one it adds."""
    before = routes.BEFORE.get(chapter)
    return routes.laters(chapter, route)[len(routes.laters(before, route)) if before else 0:]


def answered(later: Later) -> set[str]:
    return {str(o) for o, _ in (*later.sinks.arrivals, *later.answers)}


def unanswered(table: dict[str, tuple[str, ...]], own: Own = own_laters) -> list[str]:
    """One line per holding offer and route whose chapter's tables do not answer it."""
    missing: list[str] = []
    for offer, held in sorted(table.items()):
        chapters = shown_in(offer)
        assert len(chapters) == 1, f"offer {offer} is declared in {chapters or 'no chapter'}: the guard cannot place it"
        for route in ROUTE_NAMES:
            if not any(offer in answered(later) for later in own(chapters[0], route)):
                missing.append(f"offer {offer} (holds {', '.join(held)}) shows in chapter {chapters[0]}, "
                               f"and route {route} has no answer for it in that chapter's tables")
    return missing


def test_every_holding_offer_is_answered_by_every_route():
    table = holding()
    assert table, "no shipped offer holds work: the guard saw nothing"
    assert unanswered(table) == []


def test_the_guard_names_an_offer_and_route_it_is_not_answered_for():
    table = holding()
    offer = sorted(table)[0]

    def without(chapter: str, route: str) -> tuple[Later, ...]:
        return tuple(replace(later, answers=tuple(a for a in later.answers if str(a[0]) != offer),
                             sinks=replace(later.sinks, arrivals=tuple(a for a in later.sinks.arrivals if str(a[0]) != offer)))
                     for later in own_laters(chapter, route))

    found = unanswered({offer: table[offer]}, without)
    assert len(found) == len(ROUTE_NAMES), found
    assert all(f"offer {offer} " in line for line in found)
    assert all(f"route {r}" in line for r, line in zip(ROUTE_NAMES, found))
