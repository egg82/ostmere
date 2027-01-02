"""Everybody's day: mixes, rules, claims and what a full store wastes (SC41 to SC43)."""
import math
from collections.abc import Callable, Set
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER, CrewId, PersonId
from ...economy.answered import rules_turn
from ...economy.bill.prices import on_list
from ...economy.cardlife.has_them import Jobs, crews_days, jobs_of, said, work_at
from ...economy.cardlife import one_round
from ...economy.cardlife.standing import can_rule
from ...economy.cardlife.theirs import named_alone
from ...economy.cards import all_day
from ...economy.crews_mixes import kept_out
from ...economy.hands.claims import claim_of, going
from ...economy.hands.bar import bar_of, day_off, stands_idle, unfilled
from ...economy.hands.days import waits_of
from ...economy.hands.heads import before_next, next_takes
from ...economy.hands.line_runs import has_hands, length, running
from ...economy.hands.mixes import controlling, goes_by, retired_in, rule_holds, runs, shares_of, spare, took_place, waiting
from ...economy.hands.people import day_key, folk_of, jobs_of_crews, one_named
from ...economy.placing.on_crew import in_town
from ...economy.placing.party_waits import waits_for_press
from ...economy.loads.lying import by_load
from ...economy.needs.cures import curing, opened
from ...economy.needs.rules_over import job_over, over_by
from ...economy.placing.stays import stays
from ...economy.settling.finishing import first_picked, next_ruled, ruled_card
from ...economy.settling.free import kept_from
from ...economy.shares import NONE, WHOLE
from ...economy.state import CardShare, Day, Mix, MixShare, OnStore, Orders, PartyRule, Pick, Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap, SkillAt, TapRule
from ...engine.core.ids import CardId, MixId, StoreId
from ...engine.core.units import RATE_SCALE
from ..actions import Refusal, Why
from ..screen import ClaimView, DayBar
from ..told import RuleNeedView
from ..work import DayKind, DayView, QueueRow, QueueView, queues_as
from .desk import Desk
from .placing.groups import nobodys, town_mixes
from .head.over import run_left
from .head.store import lost_share
from .picked import held_off, lacking_of, lacks, line_waits, mix_row
from .tasks.day_rules import background_on, held_up
from .tasks.hours import hours_row
from .tasks.loaded import load_left

HOUR = 3600
ALL = 10_000
"""A whole day, in basis points."""
SAID = RATE_SCALE // 20
"""The least waste that is told: the page says a rate to one place (client/src/reset/shell/amounts.ts, itemsRate), and less reads 0."""


def mixes(d: Desk) -> tuple[Mix, ...]:
    """The player's own. A card the catalogue has lost is left out, and one that the story gave another's place stands as that."""
    return tuple(Mix(m.id, m.name, _parts(d, m)) for m in d.save.economy.mixes)


def _parts(d: Desk, mix: Mix) -> tuple[CardShare | MixShare, ...]:
    out: dict[CardId | MixId, CardShare | MixShare] = {}
    for part in mix.parts:
        if isinstance(part, MixShare):
            out[part.mix] = part
        elif part.card in d.catalogue.cards:
            at = goes_by(d.at.town, part.card)
            had = out.get(at)
            out[at] = CardShare(at, part.share_bp + (had.share_bp if had else 0))
    return tuple(out.values())


def over(d: Desk, mixes: tuple[Mix, ...]) -> frozenset[CardId]:
    """The cards in them whose job is done, whose store ran out, or that ended with their stretch: the share of each goes to the others."""
    cards = {p.card for m in mixes for p in m.parts if isinstance(p, CardShare)}
    return frozenset(c for c in cards if job_over(d.at.town, d.catalogue.cards[c]))


def spare_mixes(d: Desk) -> frozenset[MixId]:
    return frozenset(m.id for m in d.save.economy.mixes if spare(d.save.economy, m.id))


def greyed(d: Desk) -> dict[MixId, tuple[CardId, CardId]]:
    """Each mix that has stopped, with the job that is over and the one that has its place now, once that one is open (SC43)."""
    gone = {m.id: retired_in(d.at.town, m.id) for m in d.save.economy.mixes}
    return {mix: (cards[0], new) for mix, cards in gone.items()
            if cards and d.facts.holds(d.catalogue.cards[new := took_place(d.at.town, cards[0])[-1]].when)}


def days(d: Desk) -> tuple[DayView, ...]:
    """The player's is always there and first, since a first mix is made on it. Then the town mixes, and everybody met and in town who can be moved, with
    a row of their own or none. A crew that the sheets have no word for has no row yet:
    nothing would say whose it is. One whose people can be moved has its row as soon as somebody is on it (989).
    A crew of one named person is that person's, whatever word it has and saved or not."""
    here = in_town(d.at.town)
    crews = {c.crew for c in d.catalogue.crews if d.facts.holds(c.when) and f"crew:{c.crew}" in d.words.own}
    rows = {who for who, day in d.save.economy.days.items() if day.own is None or day != Day(None, own=day.own)}   # one left behind is no row
    sole = {crew: who for crew, who in one_named(d.at.town).items() if who in d.met}
    held, mixes = stays(d.at.town), town_mixes(d)
    people = [w for w in here if w in d.met and w != PLAYER and w not in sole.values() and (w in rows or w not in held)]
    jobs, players = jobs_of_crews(d.at.town)
    working = crews_days(d.at.town)
    can_move = {c.crew for c in d.catalogue.crews if c.open and d.facts.holds(c.when)} & crews - {*sole}
    theirs = dict.fromkeys((*(w for w in rows if w in crews and w not in here and w not in sole), *(w for w in working if w in crews),
                            *(crew for crew in sorted(can_move) if _people(d, crew))))
    crews, named, out = crews | {*sole}, named_alone(d.at.town), kept_out(d.at.town)
    kinds = dict.fromkeys(mixes, DayKind.TOWN_MIX) | dict.fromkeys(crews, DayKind.CREW)
    return tuple(_day(d, who, kinds.get(CrewId(who), DayKind.PERSON),
                      (jobs.get(CrewId(who), frozenset()) if who in crews else players)
                      | {card for card, names in named.items() if sole.get(CrewId(who), who) in names},
                      sole.get(CrewId(who)), working.get(CrewId(who), Jobs()), out) for who in (PLAYER, *mixes, *people, *theirs, *sole))


def _day(d: Desk, who: PersonId | CrewId, kind: DayKind, may_add: frozenset[CardId], person: PersonId | None,
         crews: Jobs, out: Callable[[PersonId | CrewId], frozenset[CardId]]) -> DayView:
    crew, key = kind is not DayKind.PERSON, day_key(d.at.town, who) if person else who
    day, now, known = d.save.economy.days.get(key, Day(None)), folk_of(d.at.town).now_of(key), {m.id for m in d.save.economy.mixes}
    kept = {n: rule for n, rule in enumerate(day.rules)
            if (rule.card in d.catalogue.cards if isinstance(rule, TapRule) else rule.mix in known)
            and all(not isinstance(when, OnStore) or when.store in d.catalogue.stores for when in waits_of(rule))}
    place = {n: i for i, n in enumerate(kept)}
    # a tapped job ends the walk at once: which rules can't run is asked without it, for what runs after it
    passed = now.passed if day.tap is None else runs(replace(d.at.town, economy=replace(d.at.town.economy, days={**d.at.town.economy.days, key: replace(day, tap=None)})), key).passed
    if who == PLAYER and going(d.at.town.economy):
        now = replace(now, card=None, by=None)   # the hours have the hands, and the rule its turn after them (1202)
    job, got = day.tap or now.card or crews.whole, crews   # a rule's line has the hands with nothing tapped
    if (whose := person or (None if crew else PersonId(who))) not in (None, PLAYER):
        rows = shares_of(d.at.town, now.mix) if now.card is None else {now.card: WHOLE}
        got = jobs_of(d.at.town, d.at.workers, d.at.table, whose, rows)
        # a crew's mix that has the job is what has them
        job = None if key != whose and got.whole in rows else got.whole or (None if got.crew else now.card)
    # a rule's round or step is its rule's to the end, whether or not the rule still holds
    ruled = ruled_card(d.at.town.economy) if who == PLAYER else None
    by = now.by if now.by is not None else next((n for n, rule in kept.items() if isinstance(rule, TapRule) and rule.card == job == ruled), None)
    if whose != PLAYER and job not in (None, now.card):
        by = None   # no rule of theirs is what has them
    stood = _stood(d, who, whose)
    on = said(replace(got, whole=job if whose is not None else crews.whole), whose not in (None, PLAYER) and now.mix in known)
    return DayView(who, kind, day.active if day.active in known else None, now.mix if now.mix in known else None, tuple(kept.values()),
                   tuple(i for n, i in place.items() if n in passed or held_up(d, day, n)),
                   None if by is None else place.get(by), tuple(i for n, i in place.items() if rule_holds(d.at.town, day, n)),
                   full_waste(d, person or PersonId(who)) if person or not crew else _crews_waste(d, CrewId(who)),
                   job, tuple(i for n, i in place.items() if waiting(d.at.town, day, n) == (False, True)),
                   tuple(c.id for c in d.cards if c.id in may_add), person,
                   on.parts, tuple(ClaimView(c.source, n, c.short > 0, c.owed is not None) for c, n in on.claims), got.crew, on.mix, on.job,
                   _waiting_lines(d, {*may_add, *(card for card, _ in on.parts), *shares_of(d.at.town, now.mix), *([now.card] if now.card else [])}, crew and not person),
                   rules_over=tuple((place[n], why) for n, rule in kept.items() if (why := over_by(d.at.town, rule))),
                   idle=stood[0], people=_people(d, CrewId(who)) if whose is None else (),
                   idle_bp=_unused(d, CrewId(who)) if kind is DayKind.TOWN_MIX else None, background_on=background_on(d, day, place) if who == PLAYER else (),
                   own_mix=day.own if day.own in known else None, day_off=stood[1],
                   cannot=nobodys(d, shares_of(d.at.town, now.mix), _those(d, who, whose)) if stood[0] else (),
                   kept_out=tuple(sorted({goes_by(d.at.town, card) for card in out(key)})),
                   under_next=sum(n in kept for n in day.under) if who == PLAYER else None)


def _people(d: Desk, whose: CrewId) -> tuple[PersonId, ...]:
    folk = folk_of(d.at.town)
    return tuple(who for who in folk.here if who in d.met and whose == folk.town_mix_of.get(who, folk.crew_of.get(who)))


def _unused(d: Desk, mix: CrewId) -> int | None:
    bars = [of for who in work_at(d.at.town, mix)[0] if (of := bar_of(d.at.town, d.at.workers, d.at.table, who))]
    return round(min(of.idle for of in bars) * ALL) if bars else None


def _those(d: Desk, who: PersonId | CrewId, whose: PersonId | None) -> tuple[PersonId, ...]:
    return (whose,) if whose else work_at(d.at.town, CrewId(who))[0]


def _stood(d: Desk, who: PersonId | CrewId, whose: PersonId | None) -> tuple[bool, bool]:
    """Whether all whose day it is stand idle, and whether all have a day off."""
    people = _those(d, who, whose)
    return bool(people) and all(stands_idle(d.at.town, d.at.workers, d.at.table, p) for p in people), bool(people) and day_off(d.at.town).issuperset(people)


def _short(d: Desk, card: Card) -> Refusal | None:
    """What the tile says a job is short of, where a dry store holds it or no hands are on it. A dry line has some while a little comes in."""
    why = lacks(d.at.town, card) if card.standing and line_waits(d.at.town, card) or not d.at.table.hands.get(card.id) else None
    return why if why and why.why is Why.SHORT else None


def _waiting_lines(d: Desk, cards: Set[CardId], crews: bool) -> tuple[tuple[CardId, Refusal], ...]:
    """The jobs in anybody's rows that a flag holds or that are short, and in a crew's the lines that a store holds too. While a
    scene is unread, a job the player has never looked at says nothing: its stores may be the scene's (Desk.cards)."""
    looked = d.real.page.looked.cards
    return tuple((card.id, why) for card in d.catalogue.cards.values()
                 if card.id in cards and (not d.held or card.id in looked) and (why := held_off(d.at.town, card) or _short(d, card) or (line_waits(d.at.town, card) if crews and card.standing else None)))


def rule_needs(d: Desk) -> tuple[RuleNeedView, ...]:
    jobs = tuple(card for card in d.cards if queues_as(card, d.facts))
    return tuple(RuleNeedView(state, d.words.own[f"need:{state}"], curing(d.at.town, need, jobs)) for state, need in opened(d.at.town))


def queue(d: Desk) -> QueueView:
    """The player made each entry, so all are shown, on screen or not. Only what the catalogue no longer has is left out: a sent list
    replaces the whole one."""
    entries = d.save.economy.orders.queue
    kept = [n for n, entry in enumerate(entries) if _has(d, entry)]
    on, taken = _on(d), all_day(d.at.town)
    rows = tuple(QueueRow(e, all_day=True) if n == on and isinstance(e, QueuedTap) and e.card in taken else _row(d, e) for n, e in ((n, entries[n]) for n in kept))
    economy = d.at.town.economy
    first = None if going(economy) or rules_turn(economy) else first_picked(d.at.town)
    ahead = next((n for n in kept if entries[n] is first and n != on), None)
    head = _before_under(d)
    before = next((n for n in kept if entries[n] is head), None)
    return QueueView(rows, kept.index(on) if on in kept else None, controlling(d.at.town) is not None, None if ahead is None else kept.index(ahead),
                     None if before is None else kept.index(before))


def _before_under(d: Desk) -> Queued | None:
    """The entry of Next that the rules under it wait for. A tap that waits before the rules is none of Next's own."""
    economy = d.at.town.economy
    if not economy.days.get(PLAYER, Day(None)).under or not next_takes(d.at.town):
        return None
    own = tuple(e for e in economy.orders.queue if not (isinstance(e, QueuedTap | QueuedRun) and e.before_rules))
    return controlling(replace(d.at.town, economy=replace(economy, orders=replace(economy.orders, queue=own))))


def _row(d: Desk, entry: Queued) -> QueueRow:
    """What it lacks is what its card prints, and nothing for one that has the hands (672)."""
    if isinstance(entry, QueuedMix):
        return mix_row(d.at.town, entry)
    if isinstance(entry, QueuedHours):
        return hours_row(d, entry)
    town, card = d.at.town, d.catalogue.cards[entry.card]
    bar, ahead = (length(town, entry) // RATE_SCALE, run_left(d, entry)) if isinstance(entry, QueuedRun) else (0, None)
    if isinstance(entry, QueuedRun) and has_hands(town.economy, card.id) and not entry.before_rules:
        return QueueRow(entry, bar, ahead)
    if isinstance(entry, QueuedTap) and by_load(card):
        ahead = load_left(d, card, entry)
        if entry.began is not None or ahead is not None:
            return QueueRow(entry, left_s=ahead)
    lacks = lacking_of(town, card)
    after = ruled_card(town.economy) or next_ruled(town) if entry.before_rules and not going(town.economy) else None
    flag = held_off(town, card)
    kept = () if lacks or flag or has_hands(town.economy, card.id) else kept_from(town, entry)
    ready = not lacks and not kept and waits_for_press(town, card)
    return QueueRow(entry, bar, ahead, lacks, one_round.laid(town, card), kept, flag, ready=ready, after=after)


def _has(d: Desk, entry: Queued) -> bool:
    if isinstance(entry, QueuedHours):
        return claim_of(d.at.town.economy, entry) is not None
    if not isinstance(entry, QueuedMix):
        return entry.card in d.catalogue.cards
    if isinstance(entry.until, SkillAt):
        return f"skill:{entry.until.skill}" in d.words.own
    return entry.until.store in d.catalogue.stores


def _on(d: Desk) -> int | None:
    """A run or a step of an answer's hours that has the hands, or the entry of the card that has the whole day, or else the entry that controls: a mix that no tap or
    rule is over, or a card that hands are on."""
    if (now := running(d.at.town.economy)) is not None:
        return now[0]
    if hours := going(d.at.town.economy):
        return d.at.town.economy.orders.queue.index(hours)
    if taken := all_day(d.at.town):
        return next((n for n, entry in enumerate(d.at.town.economy.orders.queue) if isinstance(entry, QueuedTap) and entry.card in taken), None)
    head = controlling(d.at.town)
    if isinstance(head, QueuedMix) and not _ruled(d) or isinstance(head, QueuedTap) and not head.before_rules and d.at.table.hands.get(head.card):
        return d.at.town.economy.orders.queue.index(head)
    return None


def _ruled(d: Desk) -> bool:
    """A tap or a rule of the player's day is over the head of the queue: without them the head's mix is what runs."""
    economy = d.at.town.economy
    day = economy.days.get(PLAYER, Day(None))
    bare = replace(economy, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: replace(before_next(d.at.town, day), active=None)})
    now = runs(replace(d.at.town, economy=bare), PLAYER)
    return now.mix is not None or now.card is not None


def bar(d: Desk) -> DayBar:
    """What each claim asks of the player's day. The parts are rounded so that their sum is the sum of the claims, rounded once."""
    of, out, asked, told = bar_of(d.at.town, d.at.workers, d.at.table, PLAYER), list[ClaimView](), NONE, 0
    for claim in of.claims if of else ():
        asked += claim.gets + claim.short
        out.append(ClaimView(claim.source, round(asked * ALL) - told, claim.short > 0, claim.owed is not None))
        told = round(asked * ALL)
    return DayBar(tuple(out), None, round(of.idle * ALL) if of else 0, unfilled(d.at.town, of) if of else ())


def _crews_waste(d: Desk, crew: CrewId) -> tuple[tuple[CardId, StoreId, int], ...]:
    who, cards = work_at(d.at.town, crew)
    return full_waste(d, *who, of=cards)


def full_waste(d: Desk, *who: PersonId, of: Set[CardId] | None = None) -> tuple[tuple[CardId, StoreId, int], ...]:
    """What these people's work comes to that the full store has no room for, where it is the first thing the card makes: the others are
    by-products (SC43). A need is no store to the player. `of` keeps to these cards, as a crew's work does."""
    table, shown, out = d.at.table, {c.id for c in d.cards}, list[tuple[CardId, StoreId, int]]()
    full = d.at.full & d.catalogue.shown_stores
    first = {c.id: c.standing.makes[0][0] for c in d.cards if c.standing and c.standing.makes}
    for line in table.lines:
        card = CardId(line.source)
        if card in shown and line.store == first.get(card) and line.store in full and line.want > line.gets and table.wasted.get(card) and (of is None or card in of):
            mine = sum((table.each.get(p, {}).get(card, NONE) for p in who), NONE)
            wasted = 0 if not mine else math.floor((line.want - line.gets) * mine / table.hands[card] * lost_share(d, line.store) * RATE_SCALE)
            if wasted >= SAID:
                out.append((card, line.store, wasted))
    return tuple(out)


def _rule(d: Desk) -> PartyRule | None:
    return (d.save.economy.orders.party or PartyRule(Pick.HAND)) if can_rule(d.facts) else None


def orders(d: Desk) -> Orders:
    """The bill's list, and the player's shares of a store that is on screen. The rule for jobs with one place, once it
    can be set. The other lists are neutral.py's."""
    splits = {s: kept for s, kept in d.save.economy.orders.splits.items() if s in d.stores}
    return Orders((), (), (), tuple(line.id for line in on_list(d.at.town)), _rule(d), splits)
