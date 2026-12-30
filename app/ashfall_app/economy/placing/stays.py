"""Who can't be moved, and so has no mix of their own either (959)."""
from collections.abc import Mapping

from ...design.ids import PLAYER, CrewId, PersonId
from ..hands.people import folk_of
from ..stores import Town
from .town_mixes import keeps


def stays(town: Town) -> Mapping[PersonId, CrewId | None]:
    """Those in town whom the player can't move, each with the crew that keeps them: the people of a crew that isn't `open` and those it
    holds, and with none whoever is out, and a `guest`, who is only drawn. The player is never one of them."""
    folk = folk_of(town)
    drawn = dict[str, object]()
    for screen in town.plan.catalogue.screens:
        if screen.kind == "people" and screen.id not in drawn and town.facts.holds(screen.when):
            drawn[screen.id] = screen.fields.get("guest", False)
    out: dict[PersonId, CrewId | None] = dict.fromkeys((*folk.away, *(who for who in folk.here if drawn.get(who))))
    for crew, record in tuple(folk.records.items())[::-1]:
        out |= {who: crew for who in folk.members(record, folk.here) if keeps(record, who)}
    out.pop(PLAYER, None)
    return out
