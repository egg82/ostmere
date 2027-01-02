"""The cards on screen, each at its place (SC22 to SC26, SC30)."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.conditions import Atom, Fact, Join, Value
from ...design.evaluate import first
from ...design.effects import Do
from ...design.ids import PLAYER, PLAYER_IS, PersonId, StateId
from ...design.saying.sums import NoNumber
from ...design.parts.worked_out import left_at
from ...economy.cardlife import bar, one_round
from ...economy.cardlife.comes_round import goes_at
from ...economy.cardlife.theirs import Named as Doers, only_one, theirs, waits_for_player
from ...economy.cardlife.parties import comes_off, party_now, restarts, together, why_not
from ...economy.cardlife.places import places_of
from ...economy.cards import Wait, asks, paces, state_of, waits
from ...economy.changes import past_room
from ...economy.hands.heads import needs_home
from ...economy.hands.by_share import lent
from ...economy.hands.cut_in import takes_now
from ...economy.hands.days import in_next
from ...economy.hands.glow import glowing
from ...economy.hands.hours import A_DAY
from ...economy.hands.mixes import places_taken, shares_of
from ...economy.hands.people import folk_of
from ...economy.hands.people import anothers, jobs_of_crews, one_named
from ...economy.hands.times import bar_shown, tap_takes, times_done
from ...economy.limits.pools import left_standing
from ...economy.limits.rooms import has_room, laid_for
from ...economy.needs.cures import gives
from ...economy.placing.could import could_work
from ...economy.placing.party_waits import lacking, ordered, waits_home
from ...economy.settling.notch import steps_of
from ...economy.settling.spans import reaches
from ...economy.stages import TOWN, by_level, goes, mixable, only_read, reached, rule_takes, takes_hands, under_way
from ...economy.state import CardState
from ...economy.stores import Town
from ...engine.core.ids import CardId, StoreId
from ...story.lines import word
from ..page import CardLook
from ..views.choices import Bar, CardView, Hour
from .party import if_empty
from .picked import could_go, lacks, not_built, waits_to_be_sent
from .seen import could_start
from ..sharing import asks_share, later_stage, short_of, tapped_short
from ..work import CardChange, CardGroup, CardTap, JobOrder, Matters, Queueing, SettingView, StageView, Named, order_of, queues_as
from .desk import Desk
from .tasks.everyday import everyday, unused
from .tasks.done import by_days, progress, turn_of
from .tasks.fill import fill
from .tasks.loaded import load_shown
from .kept import found_at, party_waits, run_waits, waited_on
from .sound.sounds import press_of
from .next.opens import gathered_at, may_queue, opens_at, step_ends_at
from .head import change

HOUR = 3600


def cards(d: Desk) -> tuple[CardView, ...]:
    ready = _ready(d)
    mine, barred, others = could_work(d.at.town, PLAYER), anothers(d.at.town), theirs(d.at.town)
    idle = {c for c, s in d.save.economy.cards.items() if under_way(s) and c in mine and not d.at.table.hands.get(c)}
    glows, a_day = glowing(d.at.town, [c for c in d.cards if c.id not in others]), _work_a_day(d)
    crews = frozenset[CardId]().union(*jobs_of_crews(d.at.town)[0].values())
    lasts = tap_takes(d.at.town, d.cards)
    made = tuple(load_shown(d, card, replace(card_view(d, card, ready.get(card.id), card.id in idle), crews_job=card.id in crews, may_queue=may_queue(d.at.town, card, card.id in idle),
                         opens_at=opens_at(d, card, ready, card.id in idle), glows=card.id == glows, work_a_day=a_day.get(card.id), tap_takes=lasts[card.id].tap if card.id in lasts else None,
                         rest_takes=lasts[card.id].rest if card.id in lasts else None, steps=steps_of(d.at.town, card), step_ends_at=step_ends_at(d, card, ready),
                         job_order=order_of(d.at.town, card), queue_as=None if card.id in barred else queues_as(card, d.facts), in_next=in_next(d.save.economy.orders.queue, card.id)))
                 for card in d.cards)
    made = tuple(replace(view, cuts_in=view.queue_as in (Queueing.TAP, Queueing.RUN) and takes_now(d.at.town, card)) for card, view in zip(d.cards, made))
    block = everyday(d)
    new = unused(d, block)
    return _in_order(tuple(_theirs(d, card, others[card.card]) if card.card in others
                           else replace(card, group=CardGroup.EVERY_DAY, nobody_on=False, fill=fill(d, card.card), changes=_news(card, new)) if card.card in block else _asking(d, card) for card in made), block)


def _news(card: CardView, new: frozenset[CardId]) -> tuple[CardChange, ...]:
    """An everyday job's "new" goes with its use, not with a look (SC24)."""
    rest = tuple(c for c in card.changes if c is not CardChange.FIRST_SHOWN)
    return (CardChange.FIRST_SHOWN, *rest) if card.card in new else rest


def _in_order(made: tuple[CardView, ...], block: tuple[CardId, ...]) -> tuple[CardView, ...]:
    """The block's cards change places among themselves into its order. Every other card stays where it was."""
    jobs = {card.card: card for card in made if card.group is CardGroup.EVERY_DAY}
    turns = iter([jobs[card] for card in block if card in jobs])
    return tuple(next(turns) if card.card in jobs else card for card in made)


def _asking(d: Desk, card: CardView) -> CardView:
    """One that is begun with no share is a job to be started, and not one under way (765). While a store is short
    there is nothing to start: a share is asked once the stores can pay (784). Where a tap has the hands, the share is only offered."""
    job = d.catalogue.cards[card.card]
    state, hands = state_of(d.save.economy, card.card), takes_hands(job, d.facts)
    waiting = tapped_short(state) or hands and under_way(state) or job.at_share
    if not ((card.nobody_on or card.one_tap is CardTap.START or waiting) and asks_share(d.at.town, job)):
        return card
    if short_of(d.at.town, job):
        return replace(card, one_tap=None)
    return replace(card, share_ask=True, one_tap=card.one_tap if hands else None,
                   group=CardGroup.COULD_START if card.group is CardGroup.UNDER_WAY and card.nobody_on else card.group)


def _theirs(d: Desk, card: CardView, who: tuple[Doers, ...]) -> CardView:
    """It takes none of the player's time. While it waits for them it stands in a group, for Town, and names who would go (SC72).
    Else it says who does it, a crew by its own word where it has a row and else those of it who are met, and asks for nothing."""
    theirs = replace(card, may_queue=False, opens_at=None, queue_as=None, cuts_in=False, glows=False)
    job = d.catalogue.cards[card.card]
    if card.job_order is JobOrder.STANDS or waits_for_player(d.at.town, job) or lacking(d.at.town, job):
        going = card.usual or tuple(p for _, people in who for p in people if p in d.met and (not isinstance(job.doer, ByParty) or why_not(d.at.town, job, p) is None))
        group = CardGroup.GOAL if job.on_tasks else CardGroup.CHANGED if card.changes else CardGroup.COULD_START
        one_tap = CardTap.START if card.lacks is None and only_one(d.at.town, job) else card.one_tap
        return replace(theirs, theirs=tuple(dict.fromkeys((Named.PERSON, p) for p in going)), group=group, one_tap=one_tap)
    sole = one_named(d.at.town)
    names = list[tuple[Named, str]]()
    for crew, people in who:
        if crew and crew not in sole and f"crew:{crew}" in d.words.own:
            names.append((Named.CREW, crew))
        else:
            names += [(Named.PERSON, p) for p in people if p in d.met]
    return replace(theirs, theirs=tuple(dict.fromkeys(names)), group=None, changes=(), one_tap=None, lacks=None)


def _work_a_day(d: Desk) -> Mapping[CardId, int]:
    """For each card under way by the hour that a running mix has: the seconds of work a day that go into it now, from all
    whose hands are on it, at the pace of its skill. To the hour, under two hours to the half, and never to nought."""
    if d.first_day:
        return {}
    town = d.at.town
    on = [now for who in town.economy.days for now in folk_of(town).runs_of(who)]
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


def card_view(d: Desk, card: Card, ready: int | None, nobody_on: bool) -> CardView:
    state, town = state_of(d.save.economy, card.id), d.at.town
    why, takes = waits(town, card), asks(town, card, None)
    turn = turn_of(d, card, state, ready)
    running, trip = under_way(state) or state.trip is not None, state.trip
    wants, laid = dict(_amounts(d, one_round.takes(town, card))), one_round.laid(town, card)
    changes = _changes(reached(state, card), takes, could_start(town, card), d.real.page.looked.cards.get(card.id)) if goes(card) or card.on_tasks or d.first_day else ()
    party = card.doer if isinstance(card.doer, ByParty) and not only_read(card) and not card.at_share else None
    lacking = lacks(town, card) if {Wait.TAP, Wait.HELD, Wait.UNFELT} & {*why} or card.standing or lent(town, card) or Wait.PILE in why and later_stage(card, state) else None
    short = () if running or lacking is None else tuple(store for store, _ in lacking.short)
    need = next(iter(waited_on(d, card.id)), None) if Wait.NEEDS in why else found_at(d, short)
    settings = {s.state: first(s.values, d.facts.holds) or () for s in card.settings}
    more, cannot_go, hurts = (None, (), ()) if need else run_waits(d, card) if card.between is not None else (None, *party_waits(d, card))
    made = CardView(
        card=card.id, lines=(*d.card_texts(card), *_left(d, card)), upside=_upside(d, card), stage=min(reached(state, card) + 1, card.stages or reached(state, card) + 1), stages=card.stages,
        inputs=tuple((store, one_round.towards(town, state, store), n) for store, n in wants.items()), laid=laid, gathered_at=gathered_at(d, card.id, wants, laid), least=party.least if party else 0,
        most=places_of(d.at.town, card) if party else 0, if_empty=if_empty(d, card), usual=_usual(d, card, party, state), settings=settings,
        back_at=trip.back_at if trip and trip.back_at > d.save.economy.time else None, goes_at=goes_at(d.save.economy, d.catalogue, card), place=card.place, in_sight=card.on_tasks, group=_group(town, card, running, why, changes), changes=changes,
        matters=_matters(running or turn is not None, Wait.PILE in why or bool(short), wants, need is not None), unmet_need=need.words if need else more, cannot_go=(lacking,) if lacking and lacking.people else cannot_go, hurts=hurts, unmet_link=need.link() if need else None, unmet_halves=need.asked if need else None, ready_at=ready if running else turn[1] if turn else None, out=tuple(p for p in trip.people if p in d.met) if trip else (),
        stage_rows=tuple(StageView(n, n <= state.stage, tuple(takes.items()), ()) for n in range(1, (card.stages or 0) + 1)),
        if_tapped=None, setting_rows=_settings(d, card, settings), count=None, links=(),
        work=bar_shown(town, d.at.table.each, card), one_tap=None if lacking else _one_tap(town, card, why), lacks=lacking, nobody_on=nobody_on,
        unfilled=party_now(town, card).unfilled if Wait.PARTY in why else None,
        no_room=card.standing is not None and not has_room(town, card), laid_for=laid_for(town, card),
        mixable=mixable(state, card) and not card.on_tasks, rule_takes=rule_takes(state, card, d.facts), press=press_of(d, card), needs_home=needs_home(town, card),
        times=times_done(d.save.economy, card, d.facts, (d.catalogue.cards[old] for old in places_taken(d.at.town).get(card.id, ()))), progress=progress(d, card, state, turn),
        gives=tuple(sorted(store for store in d.catalogue.named_stores if gives(card, store, d.facts.holds))),
        makes=_amounts(d, one_round.makes(town, card)), makes_whole=() if card.standing else tuple(s for s, n in _amounts(d, one_round.makes(town, card)) if past_room(town, s, n, card.comes_again)),
        hour=_hour(d, state, one_round.an_hour(d.at.town, card)), round_hour=_hour(d, state, one_round.round_by_hour(d.at.town, card)),
        bars=_bars(d) if card.bars else ())
    return by_days(d, card, state, made)


def _bars(d: Desk) -> tuple[Bar, ...]:
    """Whoever has something on theirs, and the player while they are away."""
    town = d.at.town
    away = (PLAYER,) if d.facts.value((Fact.STATE, PLAYER_IS)) != TOWN else ()
    return tuple(Bar(p, bar.stands(town, p)) for p in (*away, *sorted(d.met - {PLAYER})) if p == PLAYER or bar.stands(town, p))


def _hour(d: Desk, state: CardState, said: tuple[Mapping[StoreId, int], Mapping[StoreId, int]] | None) -> Hour | None:
    if said is None:
        return None
    takes, makes = said
    return Hour(tuple((store, one_round.towards(d.at.town, state, store), n) for store, n in _amounts(d, takes)), _amounts(d, makes))


def _amounts(d: Desk, of: Mapping[StoreId, int]) -> tuple[tuple[StoreId, int], ...]:
    """Every store a card makes or takes is named on it, had or not (SC80). A need or a count is no store."""
    return tuple((store, n) for store, n in of.items() if store in d.catalogue.named_stores)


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


def _one_tap(town: Town, card: Card, why: tuple[Wait, ...]) -> CardTap | None:
    if not isinstance(card.doer, ByParty) or card.at_share:
        return CardTap.START if Wait.TAP in why or lent(town, card) else None
    if (order := order_of(town, card)) is JobOrder.STANDS or order is None and lacking(town, card):
        return None
    if comes_off(town, card):
        return CardTap.STOP
    return CardTap.START if restarts(town, card) or Wait.PARTY in why and not card.doer.least and not not_built(card) else None


def _changes(stage: int, takes: Mapping[StoreId, int], could: bool, looked: CardLook | None) -> tuple[CardChange, ...]:
    if looked is None:
        return (CardChange.FIRST_SHOWN,)
    if looked.stage != stage:
        return (CardChange.NEW_STAGE,)
    need = (CardChange.NEED_MET,) if could and not looked.could_start else ()
    return (*need, *((CardChange.PRICE,) if dict(looked.price) != dict(takes) else ()))


def _group(town: Town, card: Card, running: bool, why: tuple[Wait, ...], changes: tuple[CardChange, ...]) -> CardGroup | None:
    if card.on_tasks:
        return CardGroup.GOAL
    if not goes(card):
        return None
    if changes:
        return CardGroup.CHANGED
    if running:
        return CardGroup.UNDER_WAY
    return CardGroup.COULD_START if not set(why) - {Wait.TAP, Wait.PILE, Wait.HELD} or waits_to_be_sent(town, card) else None


def _matters(running: bool, short: bool, takes: Mapping[StoreId, int], need: bool) -> Matters:
    if running:
        return Matters.TIME_LEFT
    if need:
        return Matters.NEED
    if short:
        return Matters.SHORT
    return Matters.PRICE if takes else Matters.NOTHING


def _usual(d: Desk, card: Card, party: ByParty | None, state: CardState) -> tuple[PersonId, ...]:
    """Those the player last sent, less whoever can't go now or isn't offered any more. Where that leaves nobody, those who go when nobody is named.
    Those who are named and wait to leave come first, and the player counts as home on a job that waits for them."""
    if party is None:
        return ()
    if ordered(d.at.town, card):
        return tuple(p for p in state.next_party or () if p in d.met)
    sent, home = state.last_trip.people if state.last_trip else (), {PLAYER} if waits_home(d.at.town, card) else set[PersonId]()
    can = (tuple(p for p in some if p in could_go(party) and p in d.met and (p in home or why_not(d.at.town, card, p) is None)) for some in (sent, party.if_empty))
    return next((together(d.at.town, card, some) for some in can if some), ())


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
