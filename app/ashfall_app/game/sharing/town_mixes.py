"""Whether a town mix can be made, named or deleted, and people moved, as they are asked for (SC41, SC72)."""
from ...design.ids import CrewId, PersonId
from ...economy import orders
from ...economy.hands.people import crews_now
from ...economy.placing.on_crew import in_town
from ...economy.placing.stays import stays
from ...economy.placing.town_mixes import FIRST, all_of
from ...economy.steps import Change
from ...economy.stores import Town
from ..actions import DeleteTownMix, NameTownMix, PlacePeople, Refusal, Why
from .asked import name_fits

MOST_TOWN_MIXES = 128
"""More than the catalogue has people, so each can have one of their own."""


def town_mix_asked(town: Town, action: NameTownMix | DeleteTownMix | PlacePeople) -> Change | Refusal:
    mixes = all_of(town.economy)
    match action:
        case NameTownMix(mix, name):
            if mix is not None and mix not in mixes:
                return Refusal(Why.GONE)
            had = next((row.name for row in town.economy.town_mixes.rows if row.id == mix), "")
            if mix is None and len(mixes) >= MOST_TOWN_MIXES or not name_fits(name, had):
                return Refusal(Why.BAD_SHAPE)
            return orders.TownMixNamed(mix, name)
        case DeleteTownMix(mix):
            if mix == FIRST:
                return Refusal(Why.NOT_OFFERED)
            return orders.TownMixDeleted(mix) if mix in mixes else Refusal(Why.GONE)
        case PlacePeople(people, to):
            return _placed(town, people, to)


def _placed(town: Town, people: tuple[PersonId, ...], to: CrewId | None) -> Change | Refusal:
    """All of them or nobody. A crew takes only those that its record names."""
    crews = crews_now(town)
    if not people or len(set(people)) < len(people) or to is None and len(all_of(town.economy)) >= MOST_TOWN_MIXES:
        return Refusal(Why.BAD_SHAPE)
    if not {*people} <= {*in_town(town)} or to is not None and to not in (*all_of(town.economy), *crews):
        return Refusal(Why.GONE)
    if can_not_move(town, *people) or to is not None and to in crews and not {*people} <= {*crews[to]}:
        return Refusal(Why.NOT_OFFERED)
    return orders.Placed(people, to)


def can_not_move(town: Town, *people: PersonId | CrewId) -> bool:
    return not stays(town).keys().isdisjoint(people)
