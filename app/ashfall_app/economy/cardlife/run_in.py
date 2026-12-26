"""The first rounds of an everyday job that a tap gives the player's hands are short (863). Each brings and takes what its whole piece does,
and the hands count for as many times more while they are on it, so nothing that is worked out by the hand-hour changes."""
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..stages import runs_by_tap
from ..state import Day, Economy

LASTS = (20, 45, 90, 180)
"""Seconds of each, from a job's first round by hand on."""
WITHOUT = frozenset((CardId("walk_snares"),))
BY_HAND = "by_hand:"
"""A tally by job: how many of these are done. It stands still once all of them are."""


def lasts(tallies: Mapping[str, int], card: Card) -> int | None:
    """The seconds of the round by hand that the job is on or that comes next. None for one that is as long as its work."""
    done = tallies.get(BY_HAND + card.id, 0)
    return LASTS[done] if done < len(LASTS) and card.id not in WITHOUT and runs_by_tap(card) else None


def one_more(economy: Economy, card: Card) -> Economy:
    """The job's round is done. It counts if the player's hands were on it by a tap."""
    if economy.days.get(PLAYER, Day(None)).tap != card.id or lasts(economy.tallies, card) is None:
        return economy
    name = BY_HAND + card.id
    return replace(economy, tallies={**economy.tallies, name: economy.tallies.get(name, 0) + 1})
