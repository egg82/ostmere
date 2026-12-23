"""The words for why somebody, or a whole party, can't go."""
from collections.abc import Iterable, Mapping

from ..actions import Refusal, Why
from ..work import Named
from .desk import Desk
from .said import called
from .waiting import waited_on

CANT = "cant_now"
"""The page's word for a `why` that the sheets have no word of its own for."""
OWN = {Why.LEFT_OUT: "cant_go_this", Why.GONE: "not_in_town"}
"""Ruling 426."""


def kept_words(d: Desk, refusals: Iterable[Refusal], short_of: int | None = None) -> Mapping[tuple[Named, str], str]:
    """`short_of` is how many more a party needs. None: nobody has counted."""
    out = dict[tuple[Named, str], str]()
    for r in refusals:
        if r.line is None and r.why is not Why.SHORT:
            out[Named.KEEPS, r.why.value] = _word(d, r.why, short_of)
        if r.card is not None and (said := waited_on(d, r.card)):
            out[Named.NEED, r.card] = said
        for person, by in r.people:
            out[Named.PERSON, person] = called(d, person, d.facts)
            if by != r.why.value:
                out[Named.KEEPS, by] = next(iter(d.texts(f"card:{by}")), "") or _word(d, _why(by), None)
    return out


def _why(by: str) -> Why:
    return next((why for why in OWN if why.value == by), Why.BUSY)


def _word(d: Desk, why: Why, short_of: int | None) -> str:
    page = d.words.page
    if why is Why.PARTY_SIZE and short_of is not None:
        return page.get("need_more_people", "").replace("{n}", str(short_of)) if short_of > 0 else page.get("party_full", "")
    return d.words.own.get(f"state:{OWN.get(why, CANT)}", page.get(CANT, ""))
