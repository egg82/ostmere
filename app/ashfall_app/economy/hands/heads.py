"""What keeps an entry of the queue from starting now. One that can't is passed over and keeps its place (mixes.controlling)."""

from ...design.cards import ByParty, Card
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId, MixId, StoreId
from ..cardlife.hurts import in_bed
from ..cardlife.parties import busy_with, needs_player
from ..cards import WAITS, Wait, is_open, state_of, waits
from ..food import is_food
from ..needs.cures import idle_need
from ..loads.laying import stands
from ..loads.lying import by_load
from ..limits.rooms import CROWDED, has_room
from ..settling.free import kept_from, lacks
from ..stages import between, held_word, own_days, runs_by_tap, takes_hands, under_way
from ..state import Queued, QueuedHours, QueuedMix, QueuedRun
from ..stores import Town
from .by_share import lent
from .line_runs import can_begin, has_hands, line_takes, waits_to_fill
from .mixes import line_of, retired, retired_in, shares_of
from ..placing.on_crew import in_town

HANDS = frozenset((Wait.TAP, Wait.DAY))
"""The queue taps it, and comes to it when the hands are free. Whether a card needs a tap follows from what runs, which asks this."""


def cant_start(town: Town, entry: Queued) -> bool:
    """Something else than the hands holds it back now, what stands above it too (SC23). A mix starts unless it has stopped (SC43) or each of its jobs
    waits (991), and a job under way is no longer held back, but by a later stretch's card that has closed."""
    if isinstance(entry, QueuedHours):
        return entry.to is None and gone(town)
    if isinstance(entry, QueuedMix):
        jobs = mix_jobs(town, entry.mix)
        return bool(retired_in(town, entry.mix)) or bool(jobs) and all(_job_waits(town, card) for card in jobs)
    if isinstance(entry, QueuedRun):
        return not has_hands(town.economy, entry.card) and (not can_begin(town, entry.card) or bool(kept_from(town, entry)))
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if by_load(card):
        return not stands(town, card) or bool(kept_from(town, entry))
    if under_way(state) and (card.stretch == OPENING or is_open(town, card)):
        return False
    return _shut(town, card) or bool(kept_from(town, entry))


def _shut(town: Town, card: Card) -> bool:
    return not is_open(town, card) or any(holds(town, card) for why, holds in WAITS if why not in HANDS)


def mix_jobs(town: Town, mix: MixId) -> tuple[Card, ...]:
    """Those that have some of its time, in its order. An emptied mix has none, and runs with the day idle under it (802)."""
    return tuple(town.plan.catalogue.cards[card] for card, share in shares_of(town, mix).items() if share > 0)


def _job_waits(town: Town, card: Card) -> bool:
    """Nothing of it can be done now: it is shut or finished, or a store it takes has run out and waits to fill."""
    if card.standing is None:
        return not under_way(state_of(town.economy, card.id)) and _shut(town, card)
    return (not town.facts.holds(card.when) or retired(town, card.id) or idle_need(town, card) is not None or held_word(town.plan.catalogue, town.facts, card.id) is not None or waits_to_fill(town, card))


def queued_takes(town: Town, store: StoreId) -> bool:
    """A job of a mix in the queue draws on the store."""
    return any(card.standing and store in line_takes(town, card)
               for entry in town.economy.orders.queue if isinstance(entry, QueuedMix) for card in mix_jobs(town, entry.mix))


def ruled_takes(town: Town, store: StoreId) -> bool:
    """A rule that holds on anybody's day but the player's asks for a job that draws on the store."""
    return any(store in line_takes(town, card) for card in _ruled(town))


def crowded(town: Town) -> dict[str, int]:
    """The tallies from here on of the jobs that such rules ask for and that have no room."""
    return {name: 1 for card in _ruled(town) if not has_room(town, card, begun=(name := CROWDED + card.id) not in town.economy.tallies)}


def _ruled(town: Town) -> list[Card]:
    return [card for who, day in town.economy.days.items() if who != PLAYER
            for n in range(len(day.rules)) if (card := line_of(town, day, n)) is not None]


def fed_lacks(town: Town) -> dict[tuple[CardId, StoreId], int]:
    """What a party that has yet to leave still lacks in the stores, food and all. The piles hold the price alone."""
    out: dict[tuple[CardId, StoreId], int] = {}
    for ident, effects in town.plan.with_card.items():
        if ident in town.at_hand and (card := town.plan.catalogue.cards.get(ident)) and isinstance(card.doer, ByParty):
            state = state_of(town.economy, ident)
            if state.trip is None and between(state, card) and any(is_food(card, e) for e in effects) and is_open(town, card):
                out |= {(ident, store): left for store, left in lacks(town, card).items()}
    return out


def tappable(town: Town, card: Card) -> bool:
    return waits(town, card) == (Wait.TAP,) or lent(town, card) and (card.stretch == OPENING or is_open(town, card))


def gone(town: Town) -> bool:
    """The player is out, or in bed, which is the same to every job of theirs (1056). Loads want no hands."""
    return PLAYER not in in_town(town) or PLAYER in in_bed(town)


def away(town: Town, card: Card) -> bool:
    """Nothing of a later stretch is begun or paid for by an entry or a rule while the player is gone: a tap isn't taken then either."""
    return card.stretch != OPENING and not card.passes and gone(town)


def needs_home(town: Town, card: Card) -> bool:
    """The player's hands, their tap or their place in a party, while they are gone: the job they are out on isn't one (SC86)."""
    if not away(town, card) or busy_with(town.economy, town.plan.catalogue, PLAYER) == card.id:
        return False
    if isinstance(card.doer, ByParty):
        return needs_player(town, card)
    return runs_by_tap(card) or takes_hands(card, town.facts) or bool(own_days(card, town.facts))
