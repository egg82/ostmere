"""Who can't be moved, and so has no mix of their own either (959)."""
from ...design.ids import PLAYER, PersonId
from ..hands.people import Folk
from ..stores import Town
from .town_mixes import keeps


def stays(town: Town) -> set[PersonId]:
    """Those in town whom the player can't move: the people of a crew that isn't `open` and those it holds, whoever is out, and a
    `guest`, who is only drawn. The player is never one of them."""
    folk = Folk(town)
    held = {who for record in folk.records.values() for who in folk.members(record, folk.here) if keeps(record, who)}
    drawn = dict[str, object]()
    for screen in town.plan.catalogue.screens:
        if screen.kind == "people" and screen.id not in drawn and town.facts.holds(screen.when):
            drawn[screen.id] = screen.fields.get("guest", False)
    return (held | set(folk.away) | {who for who in folk.here if drawn.get(who)}) - {PLAYER}
