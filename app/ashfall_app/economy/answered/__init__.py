"""What an answer put in Next, and whose turn it is between that and the player's rules (SC81, 1202)."""
from dataclasses import replace
from typing import TypeIs

from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..hands.days import begun, credited, in_next, one_off
from ..state import UNSET, Economy, Queued, QueuedHours, QueuedTap

RULES_TURN = "rules_turn"
"""A tally that is there while a step of what an answer picked is over and a rule that is due has a round before the next one. It goes with
the last such entry. A save without it is one where the next turn is the entry's."""


def picked(entry: Queued) -> TypeIs[QueuedTap | QueuedHours]:
    """An answer put it there (SC81)."""
    return isinstance(entry, QueuedHours) or isinstance(entry, QueuedTap) and entry.answered


def rules_turn(economy: Economy) -> bool:
    return RULES_TURN in economy.tallies and any(picked(entry) for entry in economy.orders.queue)


def to_the_rules(economy: Economy) -> Economy:
    return replace(economy, tallies={**economy.tallies, RULES_TURN: 1})


def had_turn(economy: Economy) -> Economy:
    """A rule has had its round."""
    return replace(economy, tallies={name: n for name, n in economy.tallies.items() if name != RULES_TURN}) if RULES_TURN in economy.tallies else economy


def credit(economy: Economy, card: CardId) -> Economy:
    """As `credited`, and the rule whose round it was has had its turn."""
    queue = economy.orders.queue
    after = replace(economy, orders=replace(economy.orders, queue=credited(queue, economy.days.get(PLAYER, UNSET), card)))
    return after if begun(queue, card) is not None else had_turn(after)


def take_off(economy: Economy, n: int) -> Economy:
    """As `one_off`, and after a step of what an answer picked the turn is the rules'."""
    queue = economy.orders.queue
    after = replace(economy, orders=replace(economy.orders, queue=one_off(queue, n)))
    return to_the_rules(after) if picked(queue[n]) else after


def step_over(was: tuple[Queued, ...], now: tuple[Queued, ...]) -> bool:
    """Of two lists, the second has a step fewer to do of what an answer picked. One that the hands only left has as many."""
    return any(e not in now if isinstance(e, QueuedHours) and e.to is not None
               else isinstance(e, QueuedTap) and e.answered and e.began is not None and in_next(now, e.card) < in_next(was, e.card) for e in was)
