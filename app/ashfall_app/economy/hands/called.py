"""A rule that taps a card, in the opening alone (ruling 462)."""
from dataclasses import replace

from ...design.ids import PLAYER
from ..cards import Wait, started, state_of, waits
from ..state import Day, Economy, TapRule
from ..stores import Town
from .mixes import runs


def begins(town: Town) -> Economy:
    """Every stage that can start does, and once none can, a rule taps."""
    economy = started(town)
    return economy if economy != town.economy else called(town)


def called(town: Town) -> Economy:
    """The first card that a rule asks for and only a tap holds back is tapped. One that needs hands waits for a tap that has them, and
    for a rule before its own that has."""
    day = town.economy.days.get(PLAYER, Day(None))
    for n, rule in enumerate(day.rules):
        if not isinstance(rule, TapRule) or n not in day.on:
            continue
        card = town.plan.catalogue.cards[rule.card]
        if waits(town, card) == (Wait.TAP,) and (card.passes or _free(town, day, n)):
            return replace(town.economy, cards={**town.economy.cards, card.id: replace(state_of(town.economy, card.id), tapped=True)})
    return town.economy


def _free(town: Town, day: Day, n: int) -> bool:
    before = replace(day, active=None, rules=day.rules[:n], on=tuple(i for i in day.on if i < n))
    now = runs(replace(town, economy=replace(town.economy, days={**town.economy.days, PLAYER: before})), PLAYER)
    return now.mix is None and now.card is None
