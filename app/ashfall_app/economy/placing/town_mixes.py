"""The town mixes: crews that the player makes (SC41). One's day is a row of Economy.days as a crew's is, and with none it is the town's open
work. Whoever has no crew and was put nowhere is on the first."""
from collections.abc import Collection

from ...design.cards import Crew
from ...design.ids import CrewId, PersonId
from ..hands.mixes import runs, saved_shares, set_by_player
from ..state import Day, Economy
from ..stores import Town

FIRST = CrewId("town")
"""It can't be deleted, and has a row in Economy.town_mixes only once the player has named it."""


def all_of(economy: Economy) -> tuple[CrewId, ...]:
    return (FIRST, *(row.id for row in economy.town_mixes.rows if row.id != FIRST))


def keeps(crew: Crew, who: PersonId) -> bool:
    """The player can't move them out of it."""
    return not crew.open or who in crew.hold


def mix_of(town: Town, who: PersonId, crews: Collection[Crew]) -> CrewId | None:
    """The town mix that `who` is on, `crews` being those that name them: none that keeps them (962). Nobody on a mix of their own is on
    one (959)."""
    placed, day = town.economy.placed.get(who), town.economy.days.get(who, Day(None))
    chosen = placed if placed in all_of(town.economy) else None
    if any(keeps(crew, who) for crew in crews) or crews and chosen is None or day.active is not None and not day.given:
        return None
    return chosen or FIRST


def works(town: Town, who: PersonId, mix: CrewId) -> bool:
    """Something is set in the town mix, and no rule of their own goes before it (960)."""
    return bool(saved_shares(town, runs(town, mix).mix)) and not set_by_player(town, who)
