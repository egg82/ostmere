"""The town mixes: crews that the player makes (SC41). One's day is a row of Economy.days as a crew's is, and with none it is the town's open
work. Whoever has no crew and was put nowhere is on the first."""
from collections.abc import Collection, Mapping, Set
from dataclasses import replace

from ...design.cards import Crew
from ...design.ids import PLAYER, CrewId, PersonId
from ...engine.core.ids import CardId
from ..hands.mixes import runs, saved_shares, set_by_player
from ..state import Day, Economy
from ..stores import Town
from .record import TownMix, TownMixes

FIRST = CrewId("town")
"""It can't be deleted, and has a row in Economy.town_mixes only once the player has named it."""


def all_of(economy: Economy) -> tuple[CrewId, ...]:
    return (FIRST, *(row.id for row in economy.town_mixes.rows if row.id != FIRST))


def keeps(crew: Crew, who: PersonId) -> bool:
    """The player can't move them out of it."""
    return not crew.open or who in crew.hold


def on_own(town: Town, who: PersonId) -> bool:
    """The player gave them a mix of their own. One that the story gave isn't."""
    day = town.economy.days.get(who, Day(None))
    return who != PLAYER and day.active is not None and not day.given


def mix_of(town: Town, who: PersonId, crews: Collection[Crew]) -> CrewId | None:
    """The town mix that `who` is on, `crews` being those that name them: none that keeps them (962). Nobody on a mix of their own is on
    one (959)."""
    placed = town.economy.placed.get(who)
    chosen = placed if placed in all_of(town.economy) else None
    if any(keeps(crew, who) for crew in crews) or crews and chosen is None or on_own(town, who):
        return None
    return chosen or FIRST


def works(town: Town, who: PersonId, mix: CrewId, able: Set[CardId]) -> bool:
    """Something is set in the town mix for whoever is `able` to do that, and no rule of their own goes before it (960)."""
    now = runs(town, mix, able)
    return (now.card is not None or bool(saved_shares(town, now.mix))) and not set_by_player(town, who, able)


def named(economy: Economy, mix: CrewId | None, name: str) -> Economy:
    """None makes a new one, which comes last."""
    had = economy.town_mixes
    if mix is None:
        row = TownMix(CrewId(f"{FIRST}_{had.newest + 1}"), name)
        return replace(economy, town_mixes=TownMixes((*had.rows, row), had.newest + 1))
    rows = tuple(replace(row, name=name) if row.id == mix else row for row in had.rows)
    if mix == FIRST and all(row.id != FIRST for row in rows):
        rows = (TownMix(FIRST, name), *rows)
    # the first with the game's own name has no row, as before it was named
    return replace(economy, town_mixes=replace(had, rows=tuple(row for row in rows if row != TownMix(FIRST, ""))))


def deleted(economy: Economy, mix: CrewId) -> Economy:
    """Whoever is on it goes to the first (961). The mix that ran in it stays among the player's."""
    return replace(economy, town_mixes=replace(economy.town_mixes, rows=tuple(row for row in economy.town_mixes.rows if row.id != mix)),
                   placed={who: FIRST if at == mix else at for who, at in economy.placed.items()},
                   days={who: day for who, day in economy.days.items() if who != mix})


def back_on(economy: Economy, whose: PersonId | CrewId, sole: Mapping[CrewId, PersonId]) -> Mapping[PersonId, CrewId]:
    """The mix of whoever is a crew of one is that crew's: put on it, they are back there from wherever they were put."""
    of = next(((crew, who) for crew, who in sole.items() if whose in (crew, who)), None)
    return economy.placed if of is None or economy.placed.get(of[1], of[0]) == of[0] else {**economy.placed, of[1]: of[0]}


def placed(economy: Economy, people: tuple[PersonId, ...], to: CrewId | None, sole: Mapping[CrewId, PersonId]) -> Economy:
    """They leave the mix of their own, which stays among the player's, and keep their rules (960). With `to` None they are the first on
    a new town mix. `sole`: the crews of one, whose day is their person's, so it goes on with them there, with the mix they had."""
    economy = economy if to is not None else named(economy, None, "")
    at = to or economy.town_mixes.rows[-1].id
    days = dict(economy.days)
    for who in people:
        day = days.get(who)
        if day is not None and sole.get(at) == who:
            days[who] = replace(day, active=day.active or day.own, own=None if day.active is None else day.own)
        elif day is not None:
            own = day.own if day.active is None or day.given or who == PLAYER else day.active
            days[who] = replace(day, active=None, given=False, own=own)
            if days[who] == Day(None):
                del days[who]
    return replace(economy, days=days, placed={**economy.placed, **dict.fromkeys(people, at)})
