"""What keeps a party from leaving, for the board that asks before anybody is sent and for `Send` itself."""
from collections.abc import Mapping
from dataclasses import dataclass, replace

from ...design.cards import ByParty, Card
from ...design.ids import OPENING, PLAYER, PersonId, StateId
from ...economy.cardlife import one_round, parties
from ...economy.cardlife.hurts import in_bed
from ...economy.cardlife.places import places_of
from ...economy.cards import Wait, asks, base, is_open, send, set_now, state_of, waits
from ...economy.hands.called import over
from ...economy.hands.cut_in import busy_with, cuts_in, line_held
from ...economy.hands.heads import away, mix_jobs, stopped
from ...economy.hands.line_runs import can_begin, price_of
from ...economy.cardlife.on_it import on_it
from ...economy.limits.rooms import has_room
from ...economy.limits.floors import spare
from ...economy.loads.laying import free, short, taken
from ...economy.loads.lying import by_load
from ...economy.needs.cures import idle_need, unfelt
from ...economy.placing.party_waits import ordered, waits_home
from ...economy.settling.once import once
from ...economy.stages import counts_taps, held_word, runs_by_tap, takes_hands
from ...economy.state import QueuedMix, Trip
from ...economy.stores import Town, amount_in
from ...engine.core.ids import CardId, LineKey, StoreId
from ..actions import Refusal, Why
from ..work import QueueRow

WHY = {parties.Why.BUSY: Why.BUSY, parties.Why.LEFT_OUT: Why.LEFT_OUT, parties.Why.GONE: Why.GONE, parties.Why.HURT: Why.HURT,
       parties.Why.ALONE: Why.DOG_ALONE, parties.Why.BAR: Why.BAR_FULL}


@dataclass(frozen=True)
class Picked:
    town: Town
    """As it is once these are named. A party that is out counts as back, since they are named for the trip after."""
    now: parties.Party
    trip: Trip
    takes: Mapping[StoreId, int]
    refusal: Refusal | None


def could_go(doer: ByParty) -> tuple[PersonId, ...]:
    return tuple(dict.fromkeys((*doer.come, *doer.if_empty)))


def picked(town: Town, card: Card, people: tuple[PersonId, ...]) -> Picked | Refusal:
    """A Refusal is for what no party could be: the card takes none, or not these."""
    if not isinstance(card.doer, ByParty) or card.at_share or not is_open(town, card):
        return Refusal(Why.GONE)
    if len(set(people)) < len(people):
        return Refusal(Why.BAD_SHAPE)
    if not set(people) <= set(could_go(card.doer)):
        return Refusal(Why.NOT_OFFERED)
    stops = not people and (card.stages is None or card.between is not None) and parties.comes_off(town, card)
    was, economy = state_of(town.economy, card.id), send(town.economy, card.id, people, stops)
    named = replace(state_of(economy, card.id), trip=None)
    there = replace(town, economy=replace(economy, cards={**economy.cards, card.id: named}))
    now = parties.party_now(there, card)
    trip = Trip(now.people, now.along, economy.time, economy.time + base(card, town.facts), set_now(card, town.facts))
    takes = asks(there, card, trip)
    if not_built(card):
        refusal = Refusal(Why.NOT_BUILT)
    elif was.trip and card.stages is not None:
        refusal = Refusal(Why.GONE)
    else:
        refusal = _cant_go(now) or (None if was.trip else _cant_start(there, card, takes))
    return Picked(there, now, trip, takes, refusal)


def not_built(card: Card) -> bool:
    """The economy doesn't send anybody on it yet: one that lands with the light, one whose places a crew fills, and one that is
    held or made up of other parties."""
    doer = card.doer
    return card.at_dawn or isinstance(doer, ByParty) and bool(doer.party_of or doer.held or doer.fill)


def waits_to_be_sent(town: Town, card: Card) -> bool:
    """A trip the player can be on, picked or `with`, that nothing but their press and goods keeps from leaving: the largest party that is
    free now is asked for."""
    doer = card.doer
    if not isinstance(doer, ByParty) or card.at_share or not (PLAYER in doer.come or parties.goes_along(town, doer)):
        return False
    why = set(waits(town, card))
    if Wait.PARTY not in why or why - {Wait.PARTY, Wait.PILE} or ordered(town, card):
        return False
    able = tuple(p for p in could_go(doer) if parties.why_not(town, card, p) is None)
    got = picked(town, card, parties.together(town, card, able)[:places_of(town, card)])
    return isinstance(got, Picked) and (got.refusal is None or got.refusal.why is Why.SHORT)


def keeps(c: parties.Cant) -> CardId | StateId:
    """The job, or the page's own word for why."""
    return c.card or StateId(WHY[c.why].value)


def _cant_go(now: parties.Party) -> Refusal | None:
    """The whole party waits for whoever can't go (ruling 393), so that comes first."""
    if now.missing:
        return Refusal(WHY[now.missing[0].why], people=tuple((c.person, keeps(c)) for c in now.missing))
    return None if now.goes else Refusal(Why.PARTY_SIZE)


def once_home(town: Town, card: Card, got: Picked) -> bool:
    """The player alone keeps it, and is out: named now, the party leaves as they come home (1130)."""
    return bool(got.now.missing) and all(c.person == PLAYER and c.why is parties.Why.BUSY for c in got.now.missing) and waits_home(town, card)


def out_on(town: Town, who: PersonId) -> CardId | None:
    """The job whose trip has them out."""
    cards = town.plan.catalogue.cards
    return next((card for card, state in town.economy.cards.items() if state.trip and not cards[card].at_share and who in on_it(town.plan.catalogue, state)), None)


@once
def lacks(town: Town, card: Card) -> Refusal | None:
    """Why a tap of it starts nothing. A card of a later stretch that takes no hands is refused while it is short: Next takes it, or it is
    ordered from whoever does it (1125)."""
    if by_load(card):
        return load_lacks(town, card)
    if held := held_off(town, card):
        return held
    others = tuple(why for why in waits(town, card) if why is not Wait.TAP)
    later = card.stretch != OPENING and (runs_by_tap(card) or takes_hands(card, town.facts))
    if card.stretch != OPENING and not later:
        return _short(town, card) if Wait.PILE in others and not isinstance(card.doer, ByParty) else None
    if later and (trip := out_on(town, PLAYER)):
        return Refusal(Why.BUSY, people=((PLAYER, trip),))
    if later and away(town, card) and PLAYER in in_bed(town):
        return Refusal(Why.HURT, line=LineKey("state:hurt_open"))
    if later and stopped(town, card):
        return Refusal(Why.GONE, people=((PLAYER, StateId(Why.GONE.value)),))
    if card.standing:
        return _line_lacks(town, card)
    if not others:
        busy = busy_with(town) if takes_hands(card, town.facts) and not cuts_in(town, card) else None
        return Refusal(Why.BUSY, card=busy, unfelt=unfelt(town, card)) if busy else None
    return _short(town, card) if Wait.PILE in others else Refusal(Why.GREYED, waits=others, card=card.id)


def _short(town: Town, card: Card) -> Refusal:
    return Refusal(Why.SHORT, short=_short_of(town, card, asks(town, card, None)))


def load_lacks(town: Town, card: Card) -> Refusal | None:
    """Why no load can be laid now. While one lies there, there is nothing to tap."""
    if held := held_off(town, card):
        return held
    if not free(town, card):
        full = not taken(town, card) and not has_room(town, card)
        return Refusal(Why.GREYED, card=card.id) if full else Refusal(Why.GONE)
    less = short(town, card)
    return Refusal(Why.SHORT, short=tuple(less.items())) if less else None


def tap_lacks(town: Town, card: Card) -> Refusal | None:
    """Why a tap is refused. One that only waits for the hands is taken, and goes into Next."""
    why = lacks(town, card)
    counts = card.standing is not None or counts_taps(card, town.facts)
    return None if why and why.why is Why.BUSY and why.card is not None and counts else why


def held_off(town: Town, card: Card) -> Refusal | None:
    """A job that nobody is on and that is kept back: by a flag, with the flag's word as the reason, or as one for a need that nobody
    can have."""
    if (state := idle_need(town, card)) and (card.standing or Wait.UNFELT in waits(town, card)):
        return Refusal(Why.GREYED, waits=(Wait.UNFELT,), unfelt=state)
    word = held_word(town.plan.catalogue, town.facts, card.id)
    if not word or (busy_with(town) == card.id if card.standing else Wait.HELD not in waits(town, card)):
        return None
    return Refusal(Why.GREYED, line=LineKey(f"state:{word}"), waits=(Wait.HELD,))


def _line_lacks(town: Town, card: Card) -> Refusal | None:
    if held := line_held(town, card):
        return Refusal(Why.BUSY, card=held)
    if busy_with(town) == card.id:
        return None
    if runs_by_tap(card) and not has_room(town, card):
        return Refusal(Why.GREYED, card=card.id)
    if can_begin(town, card.id):
        return None
    return _line_short(town, card) or Refusal(Why.GREYED, card=card.id, unfelt=unfelt(town, card))


def _line_short(town: Town, card: Card) -> Refusal | None:
    short = {s: less for s, n in price_of(town, card.id).items() if (less := n - spare(town, s)) > 0}
    for store, less in _dry(town, card).items():
        short[store] = max(less, short.get(store, 0))
    return Refusal(Why.SHORT, short=tuple(short.items())) if short else None


def _dry(town: Town, card: Card) -> Mapping[StoreId, int]:
    """What each store that has run out under the line lacks of the hour's worth it must hold again (stores.is_short)."""
    takes = price_of(town, card.id)
    return {p.store: less for p in town.economy.pauses if p.store in takes and (less := p.resume_at - amount_in(town.economy, p.store)) > 0}


def line_waits(town: Town, card: Card) -> Refusal | None:
    """What a line that a dry store holds is short of, in a crew's hands as in the player's (823). None for one that runs."""
    short = _dry(town, card)
    return Refusal(Why.SHORT, short=tuple(short.items())) if short else None


def _short_of(town: Town, card: Card, takes: Mapping[StoreId, int]) -> tuple[tuple[StoreId, int], ...]:
    pile = state_of(town.economy, card.id).pile
    return tuple((s, less) for s, n in takes.items() if (less := n - pile.get(s, 0) - spare(town, s)) > 0)


def _cant_start(town: Town, card: Card, takes: Mapping[StoreId, int]) -> Refusal | None:
    short = _short_of(town, card, takes)
    if short:
        return Refusal(Why.SHORT, short=short)
    if held := held_off(town, card):
        return held
    others = tuple(why for why in waits(town, card) if why not in (Wait.PARTY, Wait.PILE))
    return Refusal(Why.GREYED, waits=others) if others else None


def mix_row(town: Town, entry: QueuedMix) -> QueueRow:
    """One that waits says what its first job says (991): a line, what its dry stores lack of what they must hold again."""
    if not town.cant_start(town, entry):
        return QueueRow(entry)
    card = next((card for card in mix_jobs(town, entry.mix) if not over(town, card.id)), None)
    if card is None:
        return QueueRow(entry, waits=True)
    if card.standing:
        why = line_waits(town, card)
        lacks = tuple((store, amount_in(town.economy, store), amount_in(town.economy, store) + less) for store, less in (why.short if why else ()))
    else:
        lacks = lacking_of(town, card)
    return QueueRow(entry, lacks=lacks, held=held_off(town, card), waits=True, job=card.id)


def lacking_of(town: Town, card: Card) -> tuple[tuple[StoreId, int, int], ...]:
    """Each store that has less than one round takes: what there is towards it, and what it takes."""
    state = state_of(town.economy, card.id)
    return tuple((store, have, need) for store, need in one_round.takes(town, card).items()
                 if (have := one_round.towards(town, state, store)) is None or have < need)
