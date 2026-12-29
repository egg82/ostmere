"""Where a goal line and what is waiting of the coming home lead, from the parsed `when` unless `leads` says (format.md, `leads`)."""
from collections.abc import Iterator, Mapping

from ..conditions import Atom, Condition, Fact, Join, Not
from ..parts.tap import Lead, LeadTo
from ..records import HOME_SEQ, HomePart, Slot
from ..sides import listed
from .source import Json, is_list


def said_leads(leads: Mapping[str, object] | None) -> Lead | None:
    if leads is None:
        return None
    (to, name), = leads.items()
    several = name if is_list(name) else listed(name)
    return Lead(LeadTo(to), tuple(str(n) for n in several) if several else (str(name),))


def line_leads(r: Json, when: Condition) -> Lead | None:
    """`when` is the line's own, without what opening its stretch adds."""
    waiting = r["in"] == Slot.RETURN.value and r["seq"] == HOME_SEQ[HomePart.WAITING]
    if r["in"] != Slot.GOAL.value and not waiting:
        return None
    if "leads" in r:
        return said_leads(r["leads"])
    asked = {atom.name for atom, denied in _atoms(when) if atom.fact is Fact.OPEN and not denied}
    if len(asked) == 1:
        return Lead(LeadTo.OFFER, (asked.pop(),))
    undone = {atom.name for atom, denied in _atoms(when) if atom.fact in (Fact.BEGUN, Fact.DONE, Fact.STAGE) and denied}
    return Lead(LeadTo.CARD, (undone.pop(),)) if len(undone) == 1 else None


def _atoms(when: Condition, denied: bool = False) -> Iterator[tuple[Atom, bool]]:
    if isinstance(when, Atom):
        yield when, denied
    elif isinstance(when, Not):
        yield from _atoms(when.part, not denied)
    else:
        assert isinstance(when, Join)
        for part in when.parts:
            yield from _atoms(part, denied)
