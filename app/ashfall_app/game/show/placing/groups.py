"""Who stands with whom on Town, and where the player can put them (SC41, SC72)."""
from collections.abc import Mapping

from ....design.ids import PLAYER, CrewId, PersonId
from ....economy.hands.people import Folk
from ....economy.hands.mixes import set_by_player
from ....economy.placing.stays import stays
from ....economy.placing.town_mixes import FIRST, all_of
from ....economy.stores import Town
from ...drawn import Group, GroupKind
from ..desk import Desk


def town_mixes(d: Desk) -> Mapping[CrewId, str]:
    """The name of each, the first of all first: the player's, or else the game's, whose number is the id's. None while the sheets have
    no words for them, as a crew without one has no row."""
    first, more = d.words.own.get("state:town_mix"), d.words.own.get("state:town_mix_n")
    if first is None or more is None:
        return {}
    given = {row.id: row.name for row in d.at.town.economy.town_mixes.rows}
    return {mix: given.get(mix) or (first if mix == FIRST else more.replace("{n}", mix.rpartition("_")[2])) for mix in all_of(d.at.town.economy)}


def group_of(town: Town, folk: Folk, who: PersonId) -> Group | None:
    """None for somebody who isn't in town or is out on a job."""
    if mix := folk.town_mix_of.get(who):
        return Group(GroupKind.TOWN_MIX, mix)
    # their own mix gets their time before any crew's work does, so a crew member with one is on it
    if who in folk.here and set_by_player(town, folk.day_key(who)):
        return Group(GroupKind.OWN_MIX, who)
    crew = folk.crew_of.get(who)
    return Group(GroupKind.CREW, crew) if crew else None


class Places:
    """Where each can be put by PlacePeople, and why whoever can't be moved stays."""

    def __init__(self, d: Desk, folk: Folk) -> None:
        self._own, self._folk, self._held = d.words.own, folk, stays(d.at.town)
        self._mixes = tuple(town_mixes(d))

    def of(self, who: PersonId) -> tuple[CrewId, ...]:
        """The one they are at among them."""
        if who == PLAYER or who in self._held or who not in self._folk.here:
            return ()
        return (*self._mixes, *(crew for crew, people in self._folk.named.items() if who in people))

    def why(self, who: PersonId) -> str | None:
        crew = self._held.get(who)
        return self._own.get(f"state:stays:{crew}") if crew else None
