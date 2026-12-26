"""A tap while another card has the player's hands (main's design/orders/cure-cut-in.txt, "CURE CUT-IN")."""
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId
from ..cardlife.comes_round import called_off
from ..cardlife.parties import comes_off
from ..cardlife.run_in import long
from ..cards import Wait, all_day, send, start, state_of, waits
from ..changes import unlaid
from ..needs.cures import cures_shown
from ..stages import started_once, takes_hands, under_way
from ..state import Day, Economy, Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..stores import Town
from .by_share import lent
from .line_runs import can_begin, sent_again, tapped
from .mixes import in_hand, rule_holds


def busy_with(town: Town) -> CardId | None:
    """The card that has the hands: one that was tapped, or a line that a rule or an entry runs. A mix has them for nobody."""
    return in_hand(town, town.economy.days.get(PLAYER, Day(None)))


def line_held(town: Town, card: Card) -> CardId | None:
    """The card, a line's run too, that keeps the hands from a tap of this line."""
    busy = busy_with(town)
    return busy if busy and card.standing and busy != card.id and not yields(town, busy) and not cuts_in(town, card) else None


def cuts_in(town: Town, card: Card) -> bool:
    """A tap of it takes the hands from the card that has them: a cure does, and a card that glows, from what goes on by itself afterwards. Any
    does from one that `yields`."""
    busy = busy_with(town)
    if busy is None or busy == card.id or busy in all_day(town) or not ready(town, card):
        return False
    return (yields(town, busy) or fresh_glow(town, card) and ordered(town.economy, busy)
            or cures_shown(town, card) and not cures_shown(town, town.plan.catalogue.cards[busy]))


def yields(town: Town, busy: CardId) -> bool:
    """A build after the opening and a round of an hour or more give the hands up to any tap, and keep what is done."""
    card = town.plan.catalogue.cards[busy]
    return started_once(card) or long(card, town.facts)


def fresh_glow(town: Town, card: Card) -> bool:
    """It is marked to glow, and was never done."""
    return card.glows and state_of(town.economy, card.id).stage == 0


def ordered(economy: Economy, card: CardId) -> bool:
    """An entry of the queue has it, or a rule of the player's, one that is off too."""
    return (any(not isinstance(entry, QueuedMix) and entry.card == card for entry in economy.orders.queue)
            or any(isinstance(rule, TapRule) and rule.card == card for rule in economy.days.get(PLAYER, Day(None)).rules))


def ready(town: Town, card: Card) -> bool:
    """A tap of it would have the hands, were they free."""
    if card.standing:
        return can_begin(town, card.id)
    return takes_hands(card, town.facts) and (waits(town, card) == (Wait.TAP,) or lent(town, card))


def sent(town: Town, card: CardId, people: tuple[PersonId, ...]) -> Economy:
    """`send`, after the card that is cut in on has given up the hands."""
    job = town.plan.catalogue.cards[card]
    stops = not people and (job.stages is None or job.between is not None) and comes_off(town, job)
    economy = send(_cut(town, card) if not people and cuts_in(town, job) else town.economy, card, people, stops)
    economy = economy if people else hands_on(replace(town, economy=economy), job)
    return unlaid(replace(town, economy=economy), card) if stops and called_off(state_of(economy, card), job) else economy


def hands_on(town: Town, card: Card) -> Economy:
    """The card is tapped. The player's hands go on it if it is a build of a later stretch, whose start alone puts nobody on it. The one way
    there, for the player's tap, Next and a rule."""
    economy = town.economy
    if not started_once(card) or not takes_hands(card, town.facts):
        return economy
    if not under_way(state_of(economy, card.id)) and not waits(town, card):
        economy = start(town, card)
    return replace(economy, days={**economy.days, PLAYER: replace(economy.days.get(PLAYER, Day(None)), tap=card.id)})


def queued(town: Town, queue: tuple[Queued, ...], starts: bool) -> Economy:
    """The player's new list. If its first is a line that they start now, the line has the hands at once, over a rule's mix too, and a job
    that it cuts in on stands right behind it."""
    economy = replace(town.economy, orders=replace(town.economy.orders, queue=sent_again(town.economy.orders.queue, queue)))
    head, *rest = economy.orders.queue or (None,)
    if not starts or not isinstance(head, QueuedRun):
        return economy
    if not cuts_in(replace(town, economy=economy), town.plan.catalogue.cards[head.card]):
        return tapped(replace(town, economy=economy), head.card)
    cut = _cut(replace(town, economy=replace(economy, orders=replace(economy.orders, queue=tuple(rest)))), head.card)
    return tapped(replace(town, economy=replace(cut, orders=replace(cut.orders, queue=(head, *cut.orders.queue)))), head.card)


def _cut(town: Town, by: CardId) -> Economy:
    """The job that had the hands keeps what is done of it, and goes to the front of the queue unless a rule that is on or an entry has it.
    A line's run has its count in its entry or in `Day.bars`, and gets no entry. One that `yields` waits for another tap."""
    economy, day, busy = town.economy, town.economy.days[PLAYER], busy_with(town)
    assert busy is not None
    if yields(town, busy):
        return _given_up(economy, day, busy, by, started_once(town.plan.catalogue.cards[busy]))
    if town.plan.catalogue.cards[busy].standing:
        return replace(economy, days={**economy.days, PLAYER: replace(day, tap=by)})
    state = state_of(economy, busy)
    ruled = any(isinstance(rule, TapRule) and rule.card == busy and rule_holds(town, day, n) for n, rule in enumerate(day.rules))
    queue = economy.orders.queue
    if not ruled and not any(isinstance(entry, QueuedTap) and entry.card == busy for entry in queue):
        queue = (QueuedTap(busy, state.stage + 1), *queue)
    return replace(economy, orders=replace(economy.orders, queue=queue), days={**economy.days, PLAYER: replace(day, tap=by)},
                   cards={**economy.cards, busy: replace(state, tapped=False)})


def _given_up(economy: Economy, day: Day, busy: CardId, by: CardId, started: bool) -> Economy:
    """With what is done of a line's run kept in `Day.bars`, and of a job's in the job."""
    runs = [entry for entry in economy.orders.queue if isinstance(entry, QueuedRun) and entry.card == busy]
    done = day.bars.get(busy, 0) + sum(entry.done for entry in runs)
    queue = tuple(entry for entry in economy.orders.queue if entry not in runs)
    cards = economy.cards if started or busy not in economy.cards else {**economy.cards, busy: replace(economy.cards[busy], tapped=False)}
    return replace(economy, orders=replace(economy.orders, queue=queue), cards=cards,
                   days={**economy.days, PLAYER: replace(day, tap=by, bars={**day.bars, busy: done} if done else day.bars)})
