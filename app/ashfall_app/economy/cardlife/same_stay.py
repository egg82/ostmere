"""One more job in the same stay over the flats (EN92): the entry behind a party's job in Next, in the same street, starts as what they do there
is done, and the way home comes after it. Who can and when goes by the trip's own times and the queue, so the save has no more than those."""
from collections.abc import Iterator
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.conditions import Fact
from ...design.ids import alone
from ...engine.core.ids import CardId
from ..cards import base, is_open, start, state_of
from ..changes import stops_short
from ..fires import taken_along
from ..limits.pools import nothing_over
from ..stages import own_trip
from ..state import CardState, Economy, QueuedTap, Trip
from ..stores import Town
from ..walkers.crossing import half
from ..went import back_home, over
from ..placing.party_waits import waits_for_press
from .parties import party_now


def there_until(town: Town, card: CardId) -> int | None:
    """When what the party does over there is done, while the way home is still to come. None for the second job of a stay, whose `back_at` is
    when they are home, and for a trip that left with its time reckoned the older way: it ends as it was promised."""
    state = state_of(town.economy, card)
    job = town.plan.catalogue.cards[card]
    if state.trip is None or state.ends is None or state.held or job.street is None or not job.crosses:
        return None
    left, back = state.trip.left_at, state.trip.back_at
    return back if left + base(job, town.facts) != back < state.ends and half(town, job, state.trip) else None


def done_there(town: Town) -> Iterator[int]:
    return (when for card in town.economy.cards if (when := there_until(town, card)) is not None)


def told_there(town: Town, card: CardId) -> bool:
    """What the party does over there is done at this second and is told now: it goes on with one more job, or it is the player, who walks home."""
    if there_until(town, card) != town.economy.time:
        return False
    return second(town, card) is not None or _walks_alone(town, card)


def _walks_alone(town: Town, card: CardId) -> bool:
    job = town.plan.catalogue.cards[card]
    return own_trip(job, town.facts) and not stops_short(town, job) and not nothing_over(town.plan.catalogue, job, town.economy.tallies)


def walking_home(state: CardState) -> bool:
    """The job is done and told, and its party still has the way home before it."""
    return state.trip is not None and state.ends is not None and state.work is None


def walks_home(was: CardState, economy: Economy, card: CardId) -> Economy:
    """`economy` with the card finished, and its party, out on it as `was` has them, home as `was` ends."""
    assert was.trip is not None and was.ends is not None
    return replace(economy, cards={**economy.cards, card: replace(economy.cards[card], trip=replace(was.trip, back_at=was.ends), ends=was.ends)})


def home_now(economy: Economy, card: CardId) -> Economy:
    state = economy.cards[card]
    assert state.trip is not None
    return back_home(replace(economy, cards={**economy.cards, card: replace(state, trip=None, ends=None, last_trip=state.trip)}), (*state.trip.people, *state.trip.along))


def goes_on_with(town: Town, card: CardId) -> Card | None:
    """The job that the party goes on with at this second, in place of the way home."""
    return second(town, card) if there_until(town, card) == town.economy.time else None


def second(town: Town, card: CardId) -> Card | None:
    """The job that a party over there would go on with if it were done there now: the entry that Next comes to, in the same street and for
    the same people. Work at home is passed over, which nobody over there can do, and as ever an entry that couldn't start, but not one of that street."""
    job, trip = town.plan.catalogue.cards[card], state_of(town.economy, card).trip
    if trip is None or stops_short(town, job) or nothing_over(town.plan.catalogue, job, town.economy.tallies):
        return None
    home = _after(town, job)
    for entry in town.economy.orders.queue:
        if not isinstance(entry, QueuedTap) or not isinstance((then := town.plan.catalogue.cards[entry.card]).doer, ByParty):
            continue
        named = _named(home, then, trip)
        can = not town.cant_start(named, entry)
        if then.id != card and then.crosses and then.street == job.street:
            return then if can and _same(named, then, trip) else None
        if can:
            return None
    return None


def told_and_home(town: Town, card: CardId) -> tuple[int, int] | None:
    """When a party that is out finishes the card and when it is home, as Next and the stores stand now. None: nobody is out by the clock."""
    state = state_of(town.economy, card)
    if state.trip is None or state.ends is None:
        return None
    done = there_until(town, card)
    then = second(town, card) if done is not None and done >= town.economy.time else None
    if done is None or then is None:
        return done if done is not None and done >= town.economy.time and _walks_alone(town, card) else state.ends, state.ends
    named = _named(_after(town, town.plan.catalogue.cards[card]), then, state.trip)
    goes = town.leaves(named, then)
    lasts = town.lasts(named, then, goes) if goes else None
    assert goes is not None and lasts is not None
    return done, done + lasts - half(named, then, goes)


def stay(town: Town) -> tuple[CardId, int, int] | None:
    """The entry of Next that the player goes on with over there, when it starts and when they are home after it, as things stand now."""
    for card, state in town.economy.cards.items():
        if state.trip and alone((*state.trip.people, *state.trip.along)) and (done := there_until(town, card)) is not None and done >= town.economy.time:
            then, times = second(town, card), told_and_home(town, card)
            return (then.id, *times) if then and times else None
    return None


def takes_one_more(town: Town, card: Card) -> bool:
    """The player is at a job in that street with the way home still to come, so this trip of theirs can go into Next behind it, if no other has."""
    if card.street is None or not card.crosses or not own_trip(card, town.facts) or not is_open(town, card) or state_of(town.economy, card.id).trip:
        return False
    return not _lined_up(town, card) and any((done := there_until(town, c)) is not None and done >= town.economy.time and town.plan.catalogue.cards[c].street == card.street
                                             and state.trip is not None and alone((*state.trip.people, *state.trip.along)) for c, state in town.economy.cards.items())


def lines_up(town: Town, card: Card) -> bool:
    """At home: this trip of the player's and another in its street could be one stay, so it can go into Next before they leave."""
    if card.street is None or not card.crosses or not waits_for_press(town, card) or not half(town, card, None):
        return False
    lined = _lined_up(town, card)
    return len(lined) == 1 or not lined and any(c.street == card.street and c.id != card.id and c.crosses and waits_for_press(town, c) for c in town.plan.jobs)


def _lined_up(town: Town, card: Card) -> set[CardId]:
    """The other jobs of its street that wait in Next."""
    cards = town.plan.catalogue.cards
    return {e.card for e in town.economy.orders.queue if isinstance(e, QueuedTap) and e.card != card.id and cards[e.card].street == card.street
            and is_open(town, cards[e.card]) and not state_of(town.economy, e.card).trip}


def goes_on(town: Town, card: Card, then: Card) -> Economy:
    """`town` with the card finished: its party starts `then` and pays for it, and is home half a crossing after that."""
    trip = state_of(town.economy, card.id).last_trip
    assert trip is not None
    named = _named(replace(town, facts=_after(town, card).facts), then, trip)
    economy = start(named, then)
    state = economy.cards[then.id]
    assert state.trip is not None and state.ends is not None
    ends = state.ends - half(named, then, state.trip)
    went = replace(state.trip, back_at=ends)
    state = replace(state, ends=ends, trip=went)
    economy = replace(economy, cards={**economy.cards, then.id: state})
    return taken_along(replace(named, economy=economy), then, went)


def _after(town: Town, card: Card) -> Town:
    """The town with the card done and its party free."""
    state = state_of(town.economy, card.id)
    stage = state.stage + (state.trip is not None)
    done = replace(state, stage=stage, work=None, ends=None, paid={}, trip=None, last_trip=state.trip or state.last_trip)
    facts = over(town, {(Fact.DONE, card.id): True, (Fact.BEGUN, card.id): True, (Fact.STAGE, card.id): stage})
    return replace(town, facts=facts, economy=replace(town.economy, cards={**town.economy.cards, card.id: done}))


def _named(town: Town, card: Card, trip: Trip) -> Town:
    """A trip of the player's own needs no press of theirs while they are over there: its entry is that."""
    people = (*trip.people, *trip.along)
    if not alone(people) or not own_trip(card, town.facts):
        return town
    state = replace(state_of(town.economy, card.id), next_party=people)
    return replace(town, economy=replace(town.economy, cards={**town.economy.cards, card.id: state}))


def _same(town: Town, card: Card, trip: Trip) -> bool:
    goes = party_now(town, card)
    return goes.goes and {*goes.people, *goes.along} == {*trip.people, *trip.along}
