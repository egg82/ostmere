"""What keeps an entry of the queue from starting now. One that can't is passed over and keeps its place (mixes.controlling)."""

from collections.abc import Set

from ...design.cards import ByCrew, ByParty, Card
from ...design.effects import PersonTarget
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId, MixId, StoreId
from ..cardlife.hurts import in_bed
from ..cardlife.parties import busy_with, needs_player
from ..cards import WAITS, Wait, is_open, state_of, waits
from ..food import is_food
from ..needs.cures import idle_need
from ..loads.laying import beside, stands
from ..loads.lying import by_load
from ..limits.rooms import CROWDED, has_room
from ..settling.free import kept_from, lacks
from ..stages import between, finished, held_word, own_days, runs_by_tap, takes_hands, under_way
from ..state import Day, MixRule, Otherwise, Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap
from ..stores import Town
from .by_share import lent
from .days import only
from .line_runs import can_begin, has_hands, line_takes, waits_to_fill
from .mixes import can_run, line_of, retired, retired_in, rule_holds, shares_of
from .pace import stopped_at_home
from ..placing.on_crew import in_town

HANDS = frozenset((Wait.TAP, Wait.DAY))
"""The queue taps it, and comes to it when the hands are free. Whether a card needs a tap follows from what runs, which asks this."""

type Able = Set[CardId] | None
"""What somebody whose day it is can do, as `mixes.runs` has it."""


def cant_start(town: Town, entry: Queued) -> bool:
    """Something else than the hands holds it back now, what stands above it too (SC23). A mix starts unless it has stopped (SC43) or each of its jobs
    waits (991), and a job under way is no longer held back, but by a later stretch's card that has closed."""
    if isinstance(entry, QueuedHours):
        return entry.to is None and gone(town)
    if isinstance(entry, QueuedMix):
        jobs = mix_jobs(town, entry.mix)
        return bool(retired_in(town, entry.mix)) or bool(jobs) and all(stopped(town, card) or _job_waits(town, card) for card in jobs)
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if stopped(town, card):
        return True
    if isinstance(entry, QueuedRun):
        return not has_hands(town.economy, entry.card) and (not can_begin(town, entry.card) or bool(kept_from(town, entry)))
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


def stuck(town: Town, mix: MixId, able: Able, off: Set[CardId] = frozenset()) -> bool:
    """It has jobs and none can go on now for who is `able` to do those, so a rule on it is passed over (1158). `off`: what stops for the player."""
    jobs = mix_jobs(town, mix)
    return bool(jobs) and all(card.id in off or _cant_go_on(town, card, able) or CROWDED + card.id in town.economy.tallies for card in jobs)


def _cant_go_on(town: Town, card: Card, able: Able) -> bool:
    """`_job_waits`, or a job under way is closed again, or it is a job for others. One that nobody has begun is in no `able`: only the player's own
    is known to be for others."""
    if able is not None and card.id not in able and (
            card.standing or under_way(state_of(town.economy, card.id)) or isinstance(card.doer, ByCrew) and card.doer.crew == PersonTarget(PLAYER)):
        return True
    return _job_waits(town, card) or not town.facts.holds(card.when) or finished(state_of(town.economy, card.id), card)


def ruled_takes(town: Town, store: StoreId) -> bool:
    """A rule that holds asks for a job that draws on the store: one on a job, on anybody's day but the player's, or one on a mix that is stuck."""
    jobs = (card for mix, able in _ruled_mixes(town) if stuck(town, mix, able) for card in mix_jobs(town, mix) if card.standing)
    return any(store in line_takes(town, card) for card in (*_ruled(town), *jobs))


def crowded(town: Town) -> dict[str, int]:
    """The tallies from here on of the jobs that such rules ask for and that have no room. Those of a mix have one while none of it can go on."""
    full = [card.id for card in _ruled(town) if _is_full(town, card)]
    for mix, able in _ruled_mixes(town):
        jobs = {card.id: _is_full(town, card) for card in mix_jobs(town, mix)}
        if all(no_room or _cant_go_on(town, town.plan.catalogue.cards[card], able) for card, no_room in jobs.items()):
            full += [card for card, no_room in jobs.items() if no_room]
    return {CROWDED + card: 1 for card in full}


def _is_full(town: Town, card: Card) -> bool:
    return card.standing is not None and not has_room(town, card, begun=CROWDED + card.id not in town.economy.tallies)


def _ruled_mixes(town: Town) -> tuple[tuple[MixId, Able], ...]:
    """Of the rules that hold, on anybody's day, with what each of those whose day it is can do."""
    from .people import folk_of  # deferred: people -> cards -> by_share -> mixes -> here
    held = ((who, rule.mix) for who, day in town.economy.days.items() for n, rule in enumerate(day.rules)
            if isinstance(rule, MixRule) and rule_holds(town, day, n))
    return tuple(dict.fromkeys((mix, able) for who, mix in held for able in ((None,) if who == PLAYER else folk_of(town).ables(who))))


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
    return card.stretch != OPENING and not card.passes and (gone(town) or stopped(town, card))


def stopped(town: Town, card: Card) -> bool:
    """A job of the player's own hands at home, which is none while they stay away."""
    return card.stretch != OPENING and not card.passes and card.id in stopped_at_home(town) and (runs_by_tap(card) or takes_hands(card, town.facts))


def keeps_from_next(town: Town, card: Card) -> bool:
    """`away`, but for a party, which an entry sends without the player."""
    return away(town, card) and not isinstance(card.doer, ByParty)


def needs_home(town: Town, card: Card) -> bool:
    """The player's hands, their tap or their place in a party, while they are gone: the job they are out on isn't one (SC86)."""
    if not away(town, card) or busy_with(town.economy, town.plan.catalogue, PLAYER) == card.id:
        return False
    if isinstance(card.doer, ByParty):
        return needs_player(town, card)
    return runs_by_tap(card) or takes_hands(card, town.facts) or bool(own_days(card, town.facts))


def next_takes(town: Town) -> bool:
    """An entry of Next can have the player's hands now, so the rules under it wait (SC75). A tap that waits before the rules is none of its own."""
    head = next((entry for entry in town.economy.orders.queue if not (isinstance(entry, QueuedTap | QueuedRun) and entry.before_rules)
                 and not beside(town, entry) and not cant_start(town, entry)), None)
    return head is not None and (not isinstance(head, QueuedTap | QueuedRun) or not away(town, town.plan.catalogue.cards[head.card]))


def waiting_rules(town: Town, day: Day) -> Day:
    """The day without the Otherwise rule that runs, and what is after it (679)."""
    end = next((n for n, rule in enumerate(day.rules)
                if isinstance(rule, MixRule) and isinstance(rule.when, Otherwise) and can_run(town, rule.mix, None, PLAYER)), len(day.rules))
    return only(day, range(end))


def over_next(town: Town, day: Day) -> Day:
    """The day without the rules under Next, while something there can have the hands."""
    return only(day, [n for n in range(len(day.rules)) if n not in day.under]) if day.under and next_takes(town) else day


def before_next(town: Town, day: Day) -> Day:
    """The day as Next sees it: an entry goes after every rule with a condition that isn't under it, and before an Otherwise rule (679)."""
    return over_next(town, waiting_rules(town, day))
