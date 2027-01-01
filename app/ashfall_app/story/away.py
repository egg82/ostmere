"""The player out of the town, and the same save were they at home."""
from dataclasses import replace

from ..design.conditions import Fact, Name, Value
from ..design.ids import PLAYER, PersonId, StateId
from ..engine.core.ids import CardId
from .reading import Rest, Working

_IS = StateId("player_is")
_ROAD, _TOWN = "road", "town"
"""The sheets set the first where the player stays away between jobs. On a job it goes on saying the second."""


class _NotOut:
    def __init__(self, rest: Rest) -> None:
        self._rest = rest

    def value(self, name: Name) -> Value | frozenset[str]:
        return self._rest.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return None if person == PLAYER else self._rest.busy(person)


def is_out(work: Working) -> bool:
    return work.facts.busy(PLAYER) is not None or _stays_away(work)


def at_home(work: Working) -> Working:
    """Whoever else is out still is."""
    story = replace(work.story, states={**work.story.states, _IS: _TOWN}) if _stays_away(work) else work.story
    return Working(story, work.catalogue, _NotOut(work.rest), work.now)


def _stays_away(work: Working) -> bool:
    return work.facts.value((Fact.STATE, _IS)) == _ROAD
