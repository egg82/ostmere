"""A job at home whose card's `when` stops holding, while the hands are on it or it is under way in Next, leaves both that second (ruling 1099).
What its stage under way had paid comes back whole, past a store's room if it must (ruling 1103), and so does what has gathered in its pile (1110), and the work is lost. Whoever is out on a card finishes it."""
from dataclasses import replace

from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..cards import state_of
from ..changes import unlaid
from ..stages import finished
from ..state import Day, Economy, QueuedRun, QueuedTap
from ..stores import Town, amount_in, put

JOB_OVER = "job_over:"
"""Before the card's id in the tallies: the player's hands were on it and something came back, which the strip has to say."""


def shut_now(town: Town, card: CardId) -> bool:
    """Nobody has gone on it, it doesn't have the whole day, it isn't done, and its `when` doesn't hold."""
    state, job = state_of(town.economy, card), town.plan.catalogue.cards[card]
    return not (state.whole_day or state.trip or finished(state, job) or town.facts.holds(job.when))


def closed(town: Town) -> Economy:
    """The hands and what is under way. An entry of Next that was never begun goes only once its card is shut for good, as `called` has it."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    under = (e.card for e in economy.orders.queue if isinstance(e, QueuedTap | QueuedRun) and state_of(economy, e.card).work is not None)
    for card in (*([day.tap] if day.tap is not None else ()), *under):
        if shut_now(town, card):
            return _let_go(town, day, card)
    return economy


def _let_go(town: Town, day: Day, card: CardId) -> Economy:
    economy, state = town.economy, state_of(town.economy, card)
    stores, cards, tallies = dict(economy.stores), dict(economy.cards), dict(economy.tallies)
    if state.work is not None:
        for store, n in state.paid.items():
            stores[store] = put(amount_in(economy, store) + n, economy.time)
        if state.paid and day.tap == card:
            tallies[JOB_OVER + card] = 1
    if card in cards:
        left = replace(state, tapped=False)
        cards[card] = left if state.work is None else replace(left, work=None, ends=None, paid={}, pays=None, lit=False, held=False, given=0)
    queue = tuple(e for e in economy.orders.queue if not (isinstance(e, QueuedTap | QueuedRun) and e.card == card))
    days = economy.days
    if day.tap == card:
        days = {**days, PLAYER: replace(day, tap=None, step=None, bars={c: n for c, n in day.bars.items() if c != card})}
    out = replace(economy, stores=stores, cards=cards, tallies=tallies, days=days, orders=replace(economy.orders, queue=queue))
    return unlaid(replace(town, economy=out), card) if card in cards and cards[card].pile else out
