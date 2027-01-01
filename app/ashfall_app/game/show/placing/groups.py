"""Who stands with whom on Town, where the player can put them and what of the work there suits them (SC41, SC72)."""
from collections.abc import Iterable, Mapping
from functools import cached_property

from ....design.cards import ByParty, Card
from ....design.effects import PersonTarget, Who
from ....design.ids import PLAYER, CrewId, PersonId
from ....economy.cardlife.theirs import theirs
from ....economy.hands.pace import cannot, skill_pace
from ....economy.hands.people import Folk, folk_of
from ....economy.placing.stays import stays
from ....economy.placing.town_mixes import FIRST, all_of, on_own
from ....economy.shares import WHOLE
from ....economy.stores import Town
from ....engine.core.ids import CardId
from ...drawn import BentView, Group, GroupKind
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
    crew = folk.crew_of.get(who)
    if who in folk.here and on_own(town, who) and (crew is None or folk.sole.get(crew) == who):
        return Group(GroupKind.OWN_MIX, who)
    return Group(GroupKind.CREW, crew) if crew else None


def nobodys(d: Desk, cards: Iterable[CardId], people: Iterable[PersonId]) -> tuple[CardId, ...]:
    """Those of the cards that none of these people can ever do."""
    who = tuple(people)
    return tuple(c for c in cards if (card := d.catalogue.cards.get(c)) and not any(_may_do(d.at.town, card, p) for p in who))


def _may_do(town: Town, card: Card, who: PersonId) -> bool:
    if cannot(town, who, card):
        return False
    if named := theirs(town).get(card.id):
        return any(who in people for _, people in named)
    return who == PLAYER or not (card.at_share if isinstance(card.doer, ByParty) else _names_player(town, card.doer.crew))


def _names_player(town: Town, crew: Who | None) -> bool:
    return crew == PersonTarget(PLAYER) or crew is not None and folk_of(town).state_names(crew) == PLAYER


class Places:
    """Where each can be put by PlacePeople, and why whoever can't be moved stays."""

    def __init__(self, d: Desk, folk: Folk) -> None:
        self._d, self._own, self._folk, self._held = d, d.words.own, folk, stays(d.at.town)
        self._mixes = tuple(town_mixes(d))

    def of(self, who: PersonId) -> tuple[CrewId, ...]:
        """The one they are at among them."""
        if who == PLAYER or who in self._held or who not in self._folk.here:
            return ()
        return (*self._mixes, *(crew for crew, people in self._folk.named.items() if who in people))

    def bent(self, who: PersonId) -> tuple[BentView, ...]:
        """Of the jobs on screen. Nothing for somebody who can't be moved."""
        to, town, out = self.of(who), self._d.at.town, list[BentView]()
        for card in self._d.cards if to else ():
            barred = cannot(town, who, card)
            by = WHOLE if barred else skill_pace(town, who, card)
            if barred or by != WHOLE:
                unset = tuple(owner for owner in to if card.id in self._unset.get(owner, ()))
                out.append(BentView(card.id, None if barred else round((by - WHOLE) * 100), unset))
        return tuple(out)

    @cached_property
    def _unset(self) -> Mapping[CrewId, frozenset[CardId]]:
        """What the part of a day that nothing is set for works: on a town mix the open work, and in a crew with no mix its own jobs."""
        folk = self._folk
        open_, anybody = {card.id for card in folk.open}, frozenset(folk.for_all)
        out = dict.fromkeys(self._mixes, anybody)
        for crew, record in folk.records.items():
            if (now := folk.now_of(crew)).mix is None and now.card is None:
                out[crew] = folk.of_crews.get(crew, frozenset()) & open_ | anybody.intersection(record.works)
        return out

    def why(self, who: PersonId) -> str | None:
        crew = self._held.get(who)
        return self._own.get(f"state:stays:{crew}") if crew else None
