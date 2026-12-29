"""When a season's bill begins. The turn is its day 1, unless the scene that turned the season has a `bill_from`: then the bill waits for
that, and the first visit it holds on is day 1."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...design.ids import BeatId
from ..state import Economy
from ..stores import Town

HELD, BEGAN = "bill:held:", "bill:began"
"""Tallies: 1 while the bill waits, by the scene that turned the season; and the instant it began, for a season whose bill has waited."""


def turned(economy: Economy, catalogue: Catalogue, by: BeatId | None) -> Economy:
    """`by` is the scene that has turned the season. None: it was no scene."""
    tallies = {name: n for name, n in economy.tallies.items() if name != BEGAN and not name.startswith(HELD)}
    if by is not None and catalogue.beats[by].bill_from is not None:
        tallies[HELD + by] = 1
    return replace(economy, tallies=tallies)


def held(economy: Economy) -> bool:
    return _held_by(economy) is not None


def begun(town: Town) -> Economy | None:
    """The economy with this instant as the bill's day 1. None: the bill isn't waiting, or must wait longer."""
    by = _held_by(town.economy)
    if by is None:
        return None
    beat = town.plan.catalogue.beats.get(by)
    if beat is not None and beat.bill_from is not None and not town.facts.holds(beat.bill_from):
        return None
    tallies = {name: n for name, n in town.economy.tallies.items() if name != HELD + by}
    return replace(town.economy, tallies={**tallies, BEGAN: town.economy.time})


def began(economy: Economy) -> int | None:
    """None: day 1 is the day of the turn, or hasn't come."""
    return economy.tallies.get(BEGAN)


def _held_by(economy: Economy) -> BeatId | None:
    return next((BeatId(name.removeprefix(HELD)) for name in economy.tallies if name.startswith(HELD)), None)
