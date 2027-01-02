"""Whom a scene can't play without (EN19)."""
from collections.abc import Iterable

from ..catalogue import Catalogue
from ..conditions import Fact, Facts
from ..ids import PLAYER, PersonId
from ..records import Beat, Line, OnInstant, OnStage
from ..saying.versions import versions
from .landing import reached


def lines_of(beat: Beat, catalogue: Catalogue, facts: Facts) -> tuple[Line, ...]:
    """A scene that `says` a state has the lines of its value, and none when it has no value (EN18)."""
    where = beat.id if beat.says is None else facts.value((Fact.STATE, beat.says))
    return () if where is None else versions(catalogue, str(where), facts)


def needed(beat: Beat, facts: Facts, lines: tuple[Line, ...]) -> frozenset[PersonId]:
    """Whoever says one of `lines`, the scene's own, or is in `waits_for`, and the player if they are in it."""
    speakers = {PersonId(line.who) for line in lines} & set(beat.who)
    return frozenset(speakers | set(beat.waits_for) | ({PLAYER} & set(beat.who))) - left_out(beat, facts, lines)


def left_out(beat: Beat, facts: Facts, lines: Iterable[Line], out: frozenset[PersonId] = frozenset()) -> frozenset[PersonId]:
    """Who isn't there: those its sheet leaves out (ruling 1209), and those `out` on a job (ruling 1305), whom only its picture goes by.
    Whoever says one of `lines`, the scene's own, always is."""
    return (out | frozenset(person for person, when in beat.leaves_out if facts.holds(when))) - {PersonId(line.who) for line in lines}


def ready(beat: Beat, catalogue: Catalogue, facts: Facts) -> bool:
    """A visit would play it for the first time now, were everybody it needs at home."""
    if isinstance(beat.lands, OnInstant) or not facts.value((Fact.WAITS, beat.id)) or not facts.holds(beat.hush):
        return False
    return not isinstance(beat.lands, OnStage) or reached(catalogue.cards[beat.lands.card], beat.lands.stage, facts)
