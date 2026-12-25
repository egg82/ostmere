"""The cards on screen, each at its place (SC22 to SC26, SC30)."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.conditions import Atom, Fact, Join, Value
from ...design.evaluate import first
from ...design.effects import Do
from ...design.ids import PLAYER, PersonId, StateId
from ...design.saying.sums import NoNumber
from ...design.parts.worked_out import left_at
from ...economy.cardlife import one_round
from ...economy.cardlife.parties import comes_off, party_now, restarts, why_not
from ...economy.cardlife.standing import by_every_job, one_place
from ...economy.cards import Wait, asks, paces, state_of, waits
from ...economy.hands.by_share import by_share, lent
from ...economy.hands.cut_in import busy_with, line_held
from ...economy.hands.glow import glowing
from ...economy.hands.hours import A_DAY
from ...economy.hands.line_runs import bar_now, full_at, price_of
from ...economy.hands.mixes import runs, shares_of
from ...economy.hands.people import could_work
from ...economy.hands.times import round_now, times_done
from ...economy.limits.floors import floor, spare
from ...economy.limits.pools import left_standing
from ...economy.limits.rooms import has_room
from ...economy.limits.rule_lines import lines
from ...economy.needs.cures import gives
from ...economy.settling.spans import reaches
from ...economy.stages import by_level, goes, mixable, reached, under_way
from ...economy.state import CardState, Day, OnStore
from ...economy.stores import Town
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import RATE_SCALE
from ...story.lines import word
from ..page import CardLook
from ..views.choices import CardView, Hour
from .party import if_empty
from .picked import lacks, not_built
from .seen import could_start
from ..work import CardChange, CardGroup, CardTap, Matters, Queueing, SettingView, StageView, queues_as
from .desk import Desk
from .kept import found_at, waited_on
from .head import change

HOUR = 3600


def cards(d: Desk) -> tuple[CardView, ...]:
    ready = _ready(d)
    mine = could_work(d.at.town, PLAYER)
    idle = {c for c, s in d.save.economy.cards.items() if under_way(s) and c in mine and not d.at.table.hands.get(c)}
    glows, a_day = glowing(d.at.town, d.cards), _work_a_day(d)
    return tuple(replace(_card(d, card, ready.get(card.id), card.id in idle), opens_at=_opens_at(d, card, ready, card.id in idle), glows=card.id == glows,
                         work_a_day=a_day.get(card.id))
                 for card in d.cards)


def _work_a_day(d: Desk) -> Mapping[CardId, int]:
    """For each card under way by the hour that a running mix has: the seconds of work a day that go into it now, from all
    whose hands are on it, at the pace of its skill. To the hour, under two hours to the half, and never to nought."""
    if d.first_day:
        return {}
    town = d.at.town
    on = [runs(town, who) for who in town.economy.days]
    fed = {card for now in on if now.card is None for card, share in shares_of(town, now.mix).items() if share}
    out = dict[CardId, int]()
    for card, (rate, _) in paces(town, d.at.table.hands).items():
        kind = town.plan.catalogue.cards[card]
        if card in fed and d.at.table.hands.get(card) and not isinstance(kind.doer, ByParty) and not by_level(kind):
            hours = rate * A_DAY
            step = Fraction(1, 2) if hours < 2 else Fraction(1)
            out[card] = int(max(Fraction(1, 2), math.floor(hours / step + Fraction(1, 2)) * step) * HOUR)
    return out


def _ready(d: Desk) -> Mapping[CardId, int]:
    now, out = d.save.economy.time, {c: s.ends for c, s in d.save.economy.cards.items() if s.ends is not None}
    for card, (hands, left) in paces(d.at.town, d.at.table.hands).items():
        when = reaches(hands, now, left) if left else now
        if when is not None:
            out[card] = when
    return out


def _opens_at(d: Desk, card: Card, ready: Mapping[CardId, int], nobody_on: bool) -> int | None:
    """When a card of the opening that can't be tapped yet could be, as things go now: a card's "When ready" is offered on it (SC22).
    That is a line of the mix, or a card left under way, once what has the hands is done. None for one that can be tapped now or is being
    worked on, for a line that only lacks room, and where nobody can say."""
    town, kind = d.at.town, queues_as(card, d.facts)
    if kind is None:
        return None
    if kind is Queueing.RUN:
        held = line_held(town, card)
        return _done_at(d, held, ready) if held or lacks(town, card) is None else _paid_at(d, price_of(town, card.id))
    state = state_of(town.economy, card.id)
    if under_way(state):
        return _done_at(d, busy_with(town), ready) if nobody_on and not (lent(state, card, town.facts) and lacks(town, card) is None) else None
    lacking, others = lacks(town, card), set(waits(town, card)) - {Wait.TAP}
    if lacking is None or others - {Wait.PILE}:
        return None
    if not others:
        return _done_at(d, lacking.card, ready)
    pile = state_of(town.economy, card.id).pile
    return _paid_at(d, {store: n - pile.get(store, 0) for store, n in asks(town, card, None).items()})


def _paid_at(d: Desk, takes: Mapping[StoreId, int]) -> int | None:
    """When the stores hold all of it that they are short of now."""
    times = [_there(d, store, n) for store, n in takes.items() if n > spare(d.at.town, store)]
    known = [t for t in times if t is not None]
    return max(known) if known and len(known) == len(times) else None


def _done_at(d: Desk, card: CardId | None, ready: Mapping[CardId, int]) -> int | None:
    """When the card that has the hands lets them go: a line's run as its bar is full."""
    if card is None:
        return None
    end = full_at(d.at.town, d.at.table.each)
    return ready.get(card) if end is None else end


def _there(d: Desk, store: StoreId, takes: int) -> int | None:
    """When the store can pay that. None: it doesn't rise, has no room for it, or a rule that is on lets go of it before then."""
    town, cap = d.at.town, d.at.caps.get(store)
    need = takes + floor(town, store)
    if cap is not None and need > cap:
        return None
    day = town.economy.days.get(PLAYER, Day(None))
    on = [(rule, rule.when) for i, rule in enumerate(day.rules) if i in day.on]
    if any(isinstance(w, OnStore) and w.store == store and not w.over and lines(town, rule, w)[1] < need for rule, w in on):
        return None
    return reaches(d.at.table.rates.get(store, Fraction(0)), d.save.economy.time, takes - spare(town, store))


def _card(d: Desk, card: Card, ready: int | None, nobody_on: bool) -> CardView:
    state, town = state_of(d.save.economy, card.id), d.at.town
    why, takes = waits(town, card), asks(town, card, None)
    turn = _turn(d, card, state, ready)
    running, trip = under_way(state) or state.trip is not None, state.trip
    wants, laid = one_round.takes(town, card), one_round.laid(town, card)
    changes = _changes(reached(state, card), takes, could_start(town, card), d.real.page.looked.cards.get(card.id)) if goes(card) or card.on_tasks or d.first_day else ()
    party = card.doer if isinstance(card.doer, ByParty) else None
    lacking = lacks(town, card) if Wait.TAP in why or card.standing or lent(state, card, town.facts) else None
    short = () if running or lacking is None else tuple(store for store, _ in lacking.short)
    need = next(iter(waited_on(d, card.id)), None) if Wait.NEEDS in why else found_at(d, short)
    settings = {s.state: first(s.values, d.facts.holds) or () for s in card.settings}
    return CardView(
        card=card.id, lines=(*d.texts(f"card:{card.id}")[1:], *_left(d, card)), upside=_upside(d, card), stage=min(reached(state, card) + 1, card.stages or reached(state, card) + 1), stages=card.stages,
        inputs=tuple((store, _towards(town, state, store), n) for store, n in wants.items()), laid=laid, least=party.least if party else 0,
        most=(first(party.slots, d.facts.holds) or 0) if party else 0, if_empty=if_empty(d, card), usual=_usual(d, card, party, state), settings=settings,
        back_at=trip.back_at if trip and trip.back_at > d.save.economy.time else None, place=card.place, in_sight=card.on_tasks, group=_group(card, running, why, changes), changes=changes,
        matters=_matters(running or turn is not None, Wait.PILE in why or bool(short), wants, need is not None), unmet_need=need.words if need else None, unmet_link=need.link() if need else None, unmet_halves=need.asked if need else None, ready_at=ready if running else turn[1] if turn else None, out=tuple(p for p in trip.people if p in d.met) if trip else (),
        stage_rows=tuple(StageView(n, n <= state.stage, tuple(takes.items()), ()) for n in range(1, (card.stages or 0) + 1)),
        if_tapped=None, setting_rows=_settings(d, card, settings), count=None, links=(),
        work=int((first(card.work_hh, d.facts.holds) or 0) * HOUR), one_tap=None if lacking else _one_tap(town, card, why), lacks=lacking, nobody_on=nobody_on,
        one_place=one_place(town, card), every_job=by_every_job(town, card), unfilled=party_now(town, card).unfilled if Wait.PARTY in why else None,
        no_room=card.standing is not None and not has_room(town, card),
        mixable=mixable(state, card) and not card.on_tasks, queue_as=queues_as(card, d.facts),
        times=times_done(d.save.economy, card, d.facts), done_work=turn[0] if turn else _left_at(state, ready),
        gives=tuple(store for store in d.stores if gives(card, store, d.facts.holds)),
        makes=tuple((store, n) for store, n in one_round.makes(town, card).items() if store in d.stores),
        hour=_hour(d, card, state))



def _hour(d: Desk, card: Card, state: CardState) -> Hour | None:
    said = one_round.an_hour(d.at.town, card)
    if said is None:
        return None
    takes, makes = said
    return Hour(tuple((store, _towards(d.at.town, state, store), n) for store, n in takes.items() if store in d.stores),
                tuple((store, n) for store, n in makes.items() if store in d.stores))


def _left_at(state: CardState, ready: int | None) -> int | None:
    """The hand-seconds in the stage under way while nothing moves it on."""
    return state.work.start_value // RATE_SCALE if state.work is not None and ready is None else None


def _turn(d: Desk, card: Card, state: CardState, ready: int | None) -> tuple[int, int] | None:
    """What the mix has done of the round it is on, and when that ends: of a line, or of a card that a share began (ruling 454)."""
    if not d.first_day:
        return None
    if (now := bar_now(d.at.town.economy)) and now.card == card.id:   # a rule's run of a line, which no entry counts
        ends = full_at(d.at.town, d.at.table.each)
        return None if ends is None else (now.done // RATE_SCALE, ends)
    if state.work is not None and not state.tapped and ready is not None and by_share(d.at.town, card):
        return state.work.start_value // RATE_SCALE, ready
    return round_now(d.at.town, d.at.table.each, card)


def _upside(d: Desk, card: Card) -> str | None:
    """What a card is good for, in the sheets' words. The opening's are main's, with the figures of the records that do it. None
    while one has no figure."""
    said = d.words.own.get(f"upside:{card.id}")
    if said is None:
        return None
    for mark, by in zip(("{pct}", "{pct_b}"), _done_times(d, card.id), strict=False):
        said = said.replace(mark, change(by))
    return None if "{" in said else said


def _left(d: Desk, card: Card) -> tuple[str, ...]:
    """How many are left of what it cuts down, while the card says so and there are any (477)."""
    town, says = d.at.town, card.standing and card.standing.says_left
    if not card.standing or not says or not d.facts.holds(says.when):
        return ()
    left = (left_standing(town.plan, town.economy.tallies, name) for name, _ in card.standing.thins)
    return tuple(d.words.own[f"state:{says.word}"].replace("{n}", str(n)) for n in left if n)


def _done_times(d: Desk, card: CardId) -> tuple[Fraction, ...]:
    """What being done with the card multiplies, in the sheets' order."""
    done = Atom(Fact.DONE, card)
    rates = [e.amount for e in d.catalogue.effects.values()
             if e.op is Do.TIMES and isinstance(e.amount, Fraction) and (e.when == done or isinstance(e.when, Join) and e.when.every and done in e.when.parts)]
    return (*rates, *(case.value for need in d.catalogue.needs if need.fill for case in need.fill.times if case.when == done))


def _towards(town: Town, state: CardState, store: StoreId) -> int | None:
    pile = state.pile.get(store, 0)
    return pile + spare(town, store) if pile or store in town.economy.stores else None


def _one_tap(town: Town, card: Card, why: tuple[Wait, ...]) -> CardTap | None:
    if not isinstance(card.doer, ByParty) or card.at_share:
        return CardTap.START if Wait.TAP in why or lent(state_of(town.economy, card.id), card, town.facts) else None
    if comes_off(town, card):
        return CardTap.STOP
    if restarts(town, card):
        return CardTap.START
    return CardTap.START if Wait.PARTY in why and not card.doer.least and not not_built(card) else None


def _changes(stage: int, takes: Mapping[StoreId, int], could: bool, looked: CardLook | None) -> tuple[CardChange, ...]:
    if looked is None:
        return (CardChange.FIRST_SHOWN,)
    if looked.stage != stage:
        return (CardChange.NEW_STAGE,)
    need = (CardChange.NEED_MET,) if could and not looked.could_start else ()
    return (*need, *((CardChange.PRICE,) if dict(looked.price) != dict(takes) else ()))


def _group(card: Card, running: bool, why: tuple[Wait, ...], changes: tuple[CardChange, ...]) -> CardGroup | None:
    if card.on_tasks:
        return CardGroup.GOAL
    if not goes(card):
        return None
    if changes:
        return CardGroup.CHANGED
    if running:
        return CardGroup.UNDER_WAY
    return CardGroup.COULD_START if not set(why) - {Wait.TAP, Wait.PILE} else None


def _matters(running: bool, short: bool, takes: Mapping[StoreId, int], need: bool) -> Matters:
    if running:
        return Matters.TIME_LEFT
    if need:
        return Matters.NEED
    if short:
        return Matters.SHORT
    return Matters.PRICE if takes else Matters.NOTHING


def _usual(d: Desk, card: Card, party: ByParty | None, state: CardState) -> tuple[PersonId, ...]:
    """Those the player last sent, less whoever can't go now, or else those who go when nobody is named."""
    if party is None:
        return ()
    sent = state.last_trip.people if state.last_trip else ()
    return tuple(p for p in sent or party.if_empty if p in d.met and why_not(d.at.town, card, p) is None)


def _settings(d: Desk, card: Card, values: Mapping[StateId, tuple[Value, ...]]) -> tuple[SettingView, ...]:
    out = list[SettingView]()
    for state, options in values.items():
        rows = tuple((written(v), words, None) for v in options if (words := _option(d, state, v)))
        now = d.facts.value(left_at(state))
        if rows and f"setting:{state}" in d.words.own and not isinstance(now, frozenset):
            out.append(SettingView(state, None, written(now), rows, None))
    return tuple(out)


def _option(d: Desk, state: StateId, value: Value) -> str | None:
    try:
        said = word(d.catalogue, d.facts, state, value)
    except NoNumber:
        return None
    return said if isinstance(said, str) else written(int(said))


def written(value: Value) -> str:
    return str(value).lower() if isinstance(value, bool) or value is None else str(value)
