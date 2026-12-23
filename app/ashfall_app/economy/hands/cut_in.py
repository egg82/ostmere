"""A tap while another card has the player's hands (main's design/orders/cure-cut-in.txt, "CURE CUT-IN")."""
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId
from ..cards import Wait, send, state_of, waits
from ..needs.cures import cures_shown
from ..stages import takes_hands
from ..state import Day, Economy, QueuedTap, TapRule
from ..stores import Town
from .by_share import lent


def busy_with(town: Town) -> CardId | None:
    """The card that has the hands: one that was tapped, or a line that a rule or an entry runs. A mix has them for nobody."""
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    return tap if tap is not None and town.facts.holds(town.plan.catalogue.cards[tap].when) else None


def line_held(town: Town, card: Card) -> CardId | None:
    """The tapped card, a line's run too, that keeps the hands from a tap of this line. A cure isn't held: it is next in the queue."""
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    if tap is None or tap == card.id or not card.standing or not town.facts.holds(town.plan.catalogue.cards[tap].when):
        return None
    return None if cures_shown(town, card) else tap


def cuts_in(town: Town, card: Card) -> bool:
    """A tap of it takes the hands from the card that has them. A card that glows is to cut in here too, once a card can glow (F1h)."""
    busy = busy_with(town)
    if busy is None or busy == card.id or not takes_hands(card, town.facts):
        return False
    ready = waits(town, card) == (Wait.TAP,) or lent(state_of(town.economy, card.id), card, town.facts)
    return ready and cures_shown(town, card) and not cures_shown(town, town.plan.catalogue.cards[busy])


def sent(town: Town, card: CardId, people: tuple[PersonId, ...]) -> Economy:
    """`send`, after the card that is cut in on has given up the hands."""
    return send(_cut(town, card) if not people and cuts_in(town, town.plan.catalogue.cards[card]) else town.economy, card, people)


def _cut(town: Town, by: CardId) -> Economy:
    """The job that had the hands keeps what is done of it, and goes to the front of the queue unless a rule that is on or an entry has it.
    A line's run has its count in its entry or in `Day.bars`, and gets no entry."""
    economy, day, busy = town.economy, town.economy.days[PLAYER], busy_with(town)
    assert busy is not None
    if town.plan.catalogue.cards[busy].standing:
        return replace(economy, days={**economy.days, PLAYER: replace(day, tap=by)})
    state = state_of(economy, busy)
    ruled = any(isinstance(rule, TapRule) and rule.card == busy and n in day.on for n, rule in enumerate(day.rules))
    queue = economy.orders.queue
    if not ruled and not any(isinstance(entry, QueuedTap) and entry.card == busy for entry in queue):
        queue = (QueuedTap(busy, state.stage + 1), *queue)
    return replace(economy, orders=replace(economy.orders, queue=queue), days={**economy.days, PLAYER: replace(day, tap=by)},
                   cards={**economy.cards, busy: replace(state, tapped=False)})
