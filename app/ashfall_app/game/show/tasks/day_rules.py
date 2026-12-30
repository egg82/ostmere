"""What a day's own rules on a job are doing, for the page: whose job is held up, and whose load is laid."""
from collections.abc import Mapping

from ....economy.cards import waits
from ....economy.hands.heads import HANDS
from ....economy.hands.mixes import rule_holds
from ....economy.limits.rooms import has_room
from ....economy.loads.laying import taken
from ....economy.loads.lying import by_load
from ....economy.state import Day, QueuedTap, TapRule
from ..desk import Desk


def held_up(d: Desk, day: Day, n: int) -> bool:
    """The rule at that position holds, and the card it taps waits for something else than the hands."""
    if not isinstance(rule := day.rules[n], TapRule) or not rule_holds(d.at.town, day, n):
        return False
    card = d.catalogue.cards[rule.card]
    return not card.standing and not by_load(card) and any(why not in HANDS for why in waits(d.at.town, card))


def background_on(d: Desk, day: Day, place: Mapping[int, int]) -> tuple[int, ...]:
    """The rules that hold and whose load lies with room to run (1024). A load that an entry of Next asked for too is the entry's (951)."""
    town = d.at.town
    entries = {e.card for e in town.economy.orders.queue if isinstance(e, QueuedTap) and e.began is not None}
    return tuple(i for n, i in place.items() if isinstance(rule := day.rules[n], TapRule) and rule.card not in entries and rule_holds(town, day, n)
                 and by_load(card := d.catalogue.cards[rule.card]) and taken(town, card) and has_room(town, card))
