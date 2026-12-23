"""A card that is for the sick (EN121): each of them has it once, whoever has the longest left first. The sick are
`Economy.cases`, which item S5 fills (EN120)."""
from dataclasses import replace

from ...design.cards import Card
from ...design.effects import Effect, Event, Measured, On
from ..state import Case, Economy

DAY = 24 * 3600
CASE = Event("game:case")


def for_one(effect: Effect) -> bool:
    """A pay that takes days off one of the sick."""
    return effect.on is On.TIME and CASE in effect.each


def nobody_left(economy: Economy, card: Card) -> bool:
    """It is for the sick, and everybody ill has had it. The card is closed until somebody new falls ill."""
    return any(for_one(effect) for effect, _ in card.pays) and not any(_can_have(economy, c) for c in economy.cases)


def given(economy: Economy, effect: Effect) -> Economy:
    """That many days sooner up, never less than one from now."""
    who = max((c for c in economy.cases if _can_have(economy, c)), key=lambda c: c.ends, default=None)
    if who is None or isinstance(effect.amount, Measured):
        return economy
    sooner = max(who.ends - int(effect.amount * DAY), economy.time + DAY)
    fed = replace(who, ends=min(who.ends, sooner), had_liver=True)
    at = economy.cases.index(who)
    return replace(economy, cases=(*economy.cases[:at], fed, *economy.cases[at + 1:]))


def _can_have(economy: Economy, case: Case) -> bool:
    return case.ends > economy.time and not case.had_liver
