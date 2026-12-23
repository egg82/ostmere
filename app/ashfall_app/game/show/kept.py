"""The words for why somebody, or a whole party, can't go, and for what a card of the opening waits for."""
from collections.abc import Iterable, Mapping

from ...design.conditions import Atom, Condition, Fact, Join, Op
from ...design.ids import StateId
from ...design.parts.levels import Measures
from ...economy.cards import state_of
from ...engine.core.ids import CardId, StoreId
from ..actions import Refusal, Why
from ..work import Named
from .desk import Desk
from .said import called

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


def waited_on(d: Desk, card: CardId) -> str | None:
    """In the words main has on the card's face: the first need of the next stage that isn't met and has words. A store that hasn't opened is never named."""
    needs = d.catalogue.cards[card].needs.get(state_of(d.save.economy, card).stage + 1)
    lacking = (part for part in _parts(needs) if not d.facts.holds(part))
    return next((said for part in lacking if (said := _said(d, part))), None)


def _parts(needs: Condition | None) -> tuple[Condition, ...]:
    if needs is None:
        return ()
    return needs.parts if isinstance(needs, Join) and needs.every else (needs,)


def _said(d: Desk, part: Condition) -> str | None:
    if not isinstance(part, Atom):
        return None
    if part.fact is Fact.DONE:
        name = CardId(part.name)
        return _worded(d, "card", next(iter(d.texts(f"card:{name}")), None), d.catalogue.cards[name].stages)
    if part.fact is Fact.STAGE and part.op is Op.AT_LEAST and part.against == d.catalogue.cards[CardId(part.name)].stages:
        return _worded(d, "clock", d.words.own.get(f"clock_end:{part.name}"), None)
    state = d.catalogue.states.get(StateId(part.name)) if part.fact is Fact.STATE else None
    level = state.level if state else None
    if level is None or level.at_most:
        return None
    if level.measures is Measures.SKILL:
        return _worded(d, "skill", d.words.own.get(f"skill:{level.of}"), int(level.level))
    if level.measures is Measures.STORE and StoreId(level.of) in d.stores:
        return _worded(d, "store", d.words.own.get(f"item:{level.of}"), int(level.level))
    return None


def _worded(d: Desk, kind: str, name: str | None, n: int | None) -> str | None:
    words = d.words.own.get(f"wait:{kind}")
    if words is None or name is None:
        return None
    return words.replace("{when}" if kind == "clock" else f"{{{kind}}}", name).replace("{n}", str(n))
