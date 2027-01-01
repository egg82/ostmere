"""Whom the town's picture draws though the roster doesn't count them in town (1159)."""
from collections.abc import Collection, Mapping, Sequence

from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Condition, Fact, Join, Op
from ...design.facts import KeptFacts
from ...design.ids import PLAYER, PersonId
from ...design.records import Screen
from ...design.sides import TOWN
from ...economy.settling.by_facts import lives_at, state_of
from ..drawn import FigureView
from .figures import ASLEEP, Lost, Stand

EDGE = "edge"
"""What somebody's state says while they are here and haven't been taken in. On a road they stay away, as their tile says."""
POST = "post"


def not_counted(catalogue: Catalogue, facts: KeptFacts, met: Collection[PersonId]) -> frozenset[PersonId]:
    """Those of `met` at the edge, whose state can bring them into town, and whose record in force is for that very state: one for any
    state would draw them wherever they are. Being drawn makes somebody met, so nobody unmet is ever among them."""
    out = set[PersonId]()
    for person in met:
        state = catalogue.states.get(state_of(person))
        if state is None or "town" not in state.values or lives_at(facts, person) != EDGE:
            continue
        if _by_own_record(catalogue, facts, person, EDGE):
            out.add(person)
    return frozenset(out)


def from_post(catalogue: Catalogue, facts: KeptFacts, met: Collection[PersonId]) -> frozenset[PersonId]:
    """Those of `met` who live at the post and whose record in force is for that very state. Its spot says whether they are in town for now."""
    return frozenset(person for person in met if person != PLAYER and lives_at(facts, person) == POST and _by_own_record(catalogue, facts, person, POST))


def in_for_now(lodgers: Collection[PersonId], everyone: Mapping[PersonId, Stand | Lost], spots: Sequence[Screen], picture: str,
               figures: Sequence[FigureView]) -> frozenset[PersonId]:
    """Those of `from_post` who are in town now, for the town's `picture` and for their tile alike: whoever it draws, and whoever is indoors. Whoever
    had no seat left, or stands out of view, isn't."""
    seen = {figure.person for figure in figures}
    closed = {spot.id for spot in spots if spot.fields.get("closed")}
    indoors = {spot.id for spot in spots if spot.fields["picture"] in TOWN - {picture}}
    return frozenset(person for person in lodgers if person in seen or isinstance(got := everyone.get(person), Stand)
                     and (got.spot in indoors or got.spot in closed and got.pose == ASLEEP))


def _by_own_record(catalogue: Catalogue, facts: KeptFacts, person: PersonId, value: str) -> bool:
    record = next((s for s in catalogue.screens if s.kind == "people" and s.id == person and facts.holds(s.when)), None)
    return record is not None and _names(record.when, Atom(Fact.STATE, state_of(person), Op.IS, value))


def _names(when: Condition, own: Atom) -> bool:
    return when == own or isinstance(when, Join) and any(_names(part, own) for part in when.parts)
