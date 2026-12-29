"""The one place before the rules (914): a tap waits there for the end of the rule's round or step, and then the rule has the hands again."""
from collections.abc import Callable
from dataclasses import replace

from ...design.ids import PLAYER
from ..cards import all_day, waits
from ..hands.cut_in import add_first, begin, tap_it
from ..hands.days import placed
from ..hands.heads import away, tappable
from ..hands.line_runs import tapped
from ..hands.claims import going
from ..state import Day, Economy, QueuedRun, QueuedTap
from ..stages import started_once, takes_hands, under_way
from ..stores import Town
from .finishing import kept_on, next_ruled, ruled_card, ruled_round


def goes_first(town: Town, called: Callable[[Town], Economy]) -> Economy:
    """The entry that has the place starts once the hands are free. One that can't start yet keeps it, and the rule goes on."""
    economy, queue = town.economy, town.economy.orders.queue
    if (n := placed(queue)) is None or not isinstance(entry := queue[n], QueuedTap | QueuedRun):
        return economy
    others, card = (*queue[:n], *queue[n + 1:]), town.plan.catalogue.cards[entry.card]
    if entry.rule_first and ruled_card(economy) is not None:
        return replace(economy, orders=replace(economy.orders, queue=(*queue[:n], replace(entry, rule_first=False), *queue[n + 1:])))
    if _starting(town) or going(economy) or economy.days.get(PLAYER, Day(None)).tap is not None or all_day(town) or town.cant_start(town, entry) or away(town, card):
        return economy
    if (line := ruled_round(economy)) is not None and (kept := kept_on(town, line)) != economy:
        return kept
    if entry.rule_first and (given := _to_the_rule(town, called)) != economy:
        return given
    if not isinstance(entry, QueuedRun) and not tappable(town, card):
        return economy
    mine = replace(entry, before_rules=False, rule_first=False)
    there = replace(town, economy=replace(economy, orders=replace(economy.orders, queue=add_first(others, mine))))
    return tapped(there, card.id) if isinstance(mine, QueuedRun) else tap_it(begin(there, mine), card.id)


def _starting(town: Town) -> bool:
    """A job that a cure's tap or a rule has tapped starts at this instant and has the hands then."""
    jobs = ((town.plan.catalogue.cards[card], state) for card, state in town.economy.cards.items() if state.tapped and not under_way(state))
    return any(not started_once(job) and takes_hands(job, town.facts) and not waits(town, job) for job, _ in jobs)


def _to_the_rule(town: Town, called: Callable[[Town], Economy]) -> Economy:
    if (economy := called(town)) != town.economy:
        return economy
    line = next_ruled(town)
    return town.economy if line is None else tapped(town, line, ruled=True)
