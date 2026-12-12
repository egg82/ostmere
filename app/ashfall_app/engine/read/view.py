"""The read model: everything a client needs to draw a save, derived and never stored. Reading writes nothing.

The client samples these segments against its clock until `next_event`; it never simulates. Semantics: engine/design/,
"Read model" and part "CARDS", "Card panel".
"""
from dataclasses import dataclass, field

from ..core.api import next_event
from ..cards.cards import CardDef
from ..cards.counts import is_completed, work_segment
from ..core.events import Event
from .fightview import FightView, fight_views
from .guardviews import order_guards
from ..unlocks.gates import is_unlocked, shown_chips, store_cap
from ..people.gone import is_left
from ..people.sole import sole_card
from ..modifiers.heldentries import held_views
from ..core.ids import HANDS, CardId, ChipId, LaneId, MixId, StoreId
from ..core.index import index
from ..loop.motion import store_segment
from ..mixes.mixes import flatten_shares
from ..modifiers.modifiers import Run, RunKind
from ..orders.orders import when_latch
from ..cards.needs import store_need
from .phaseview import skill_bar
from ..orders.blocked import Blocked, order_blocked
from ..orders.plan import (
    OrderState, lane_order, mix_order, order_doing, order_states, running_mix_id, running_town_mix_id, town_mix_order,
)
from ..mixes.groups import group_crew, taken_roles
from ..mixes.mixruns import mix_entries, mix_gains, town_entries
from ..mixes.spent import drawn_out
from ..loop.rates import Running, contributions, lane_state, paused_drains, running, unlocked_standing
from ..core.rules import Rules
from ..validate.unlock_known import features
from ..core.segments import Segment, reach_time
from ..loop.cardsides import card_costs, card_makes
from .coverage import all_covered, covered
from .holdahead import landing
from ..core.units import BP
from ..core.state import Save
from ..offers.answershifts import answer_shifts
from ..offers.holds import held_by
from ..offers.offers import OfferDef
from ..offers.offerstate import answer_card, answer_given, is_shown
from ..unlocks.unlocks import PRESENT_ONLY, Unlock, UnlockKind, unlock_key
from .viewparts import (
    AnswerView, CardView, CompletedCard, Contribution, GuardView, HeldView, LaneBar, LedgerLine, Need, OfferView, PausedDrain,
    RunBy, SkillBar, StandingBar,
)
from ..orders.decisions import cuts_in
from ..cards.inputs import input_whole
from ..loop.work import blocker, completions, effective_cap, greyed, starved, tap_seconds, tap_work_speed


@dataclass(frozen=True)
class View:
    time: int
    next_event: Event | None
    ledger: tuple[LedgerLine, ...]
    skills: tuple[SkillBar, ...]
    standing: tuple[StandingBar, ...]
    """Every unlocked standing action no leave stopped, makers and consumers alike, in rules.standing order."""
    lanes: tuple[LaneBar, ...]
    """The lanes the player can see, in rules order: HANDS always, another lane once some card on it is unlocked and
    until its person leaves; a free one is listed with card None."""
    cards: tuple[CardView, ...]
    """Unlocked cards not completed, in rules.cards order: the card panel. A left lane's cards are in neither list."""
    completed: tuple[CompletedCard, ...]
    """Unlocked completed cards, in rules.cards order: the Completed tab."""
    greyed_mixes: tuple[MixId, ...]
    """Saved mixes holding a completed card, in save.mixes order: drawn grey, editable or deletable only."""
    chips: tuple[ChipId, ...]
    """Chips shown now, in rules.chips order."""
    chips_seen: tuple[ChipId, ...]
    """Chips shown at any time in the save (Save.chips_seen), now included, in rules.chips order."""
    unlocked: tuple[Unlock, ...]
    """The effective unlock set, sorted by unlock_key (design/core/core.txt, "Unlocks")."""
    runs_out_at: int | None
    """When the running mix first runs a store it costs to empty: the earliest empties_at among falling ledger lines
    that a card of the flattened running mix costs. None: no running mix, a greyed one, or it runs indefinitely."""
    all_covered: bool
    """No ledger line needs the player: none falling uncovered and none starved (coverage.all_covered). Live, so not
    the end on its own: ended_at is."""
    ended_at: int | None
    """When the end happened (Save.ended_at; design/unlocks/end.txt, "The end"), or None. Once set it never clears."""
    running_mix: MixId | None
    """The mix the hands run now: the first order on now whose mix is not greyed, else the player's own (save.active)
    (design/cards/cards.txt, "Order mix")."""
    mix_order: int | None
    """The index into save.orders of the order whose mix runs; None while the player's own mix runs."""
    orders_on: tuple[bool, ...]
    """orders_on[i]: orders[i]'s condition holds now (its latch)."""
    order_states: tuple[OrderState, ...]
    """order_states[i]: where orders[i] stands now, why it is off when it is (plan.order_states)."""
    offers: tuple[OfferView, ...] = ()
    """Every shown offer, in rules order (design/people/townsfolk.txt, "Read model" in part "TOWNSFOLK, INSTALLED RULES AND OFFERS")."""
    fights: tuple[FightView, ...] = ()
    """One per unlocked fight runner, cards then standing, each in rules order (design/combat/fights.txt, "FIGHTS", "View")."""
    running_town_mix: MixId | None = field(default=None, repr=False)
    """The town mix running now: the first order on now whose verb is a SwitchMix of a town mix that is not greyed;
    None when nobody runs shares (design/mixes/towns-mix.txt, "THE TOWN'S MIX"). running_mix reads hands mixes alone. Left out of the
    repr, with town_mix_order, so the recorded fingerprints (tests/cards_contract) stay those of a game with no town."""
    town_mix_order: int | None = field(default=None, repr=False)
    """The index into save.orders of the order whose town mix runs; None when none does."""
    held: tuple[HeldView, ...] = field(default=(), repr=False)
    """The cards whose while_running entries are held now, in rules.cards order (engine/design/, "ENTRIES HELD WHILE A
    CARD RUNS"). Left out of the repr, like the town's, so the recorded fingerprints stay those of a game with none."""
    order_guards: tuple[tuple[GuardView, ...], ...] = field(default=(), repr=False)
    """order_guards[i]: one per guard of orders[i], in the order of Order.unless (design/orders/rule-guards.txt, "RULE GUARDS"). Left
    out of the repr, like the town's, so the recorded fingerprints stay those of a game with no guard."""
    order_doing: tuple[int | None, ...] = field(default=(), repr=False)
    """order_doing[i]: the index in orders[i].actions of the action it runs now, else None (plan.order_doing;
    design/orders/or-else.txt, "OR ELSE"). Left out of the repr, like order_guards."""
    order_blocked: tuple[Blocked | None, ...] = field(default=(), repr=False)
    """order_blocked[i]: why orders[i], on now, taps nothing (orders/blocked.py). Left out of the repr, like order_guards."""


def view(save: Save, rules: Rules) -> View:
    """The read model of `save` at save.time. Only unlocked stores, skills, cards and chips appear (all of them when
    rules.opening is None), in rules order."""
    now = running(save, rules)
    ledger = _ledger(save, rules, now)
    unlocked_cards = [c for c in rules.cards
                      if is_unlocked(save, rules, Unlock(UnlockKind.CARD, c.id)) and not is_left(save, c.lane)]
    mixed = _mixed(save, rules)
    drawn = drawn_out(save, rules)
    done = {c.id for c in unlocked_cards if c.id in drawn or is_completed(save, rules, c.id)}
    return View(
        time=save.time, next_event=next_event(save, rules), ledger=ledger, skills=_skills(save, rules),
        standing=_standing(save, rules, now), lanes=lane_bars(save, rules),
        cards=tuple(_card_view(save, rules, now, mixed, c) for c in unlocked_cards if c.id not in done),
        completed=tuple(CompletedCard(c.id, completions(save, rules, c.id)) for c in unlocked_cards if c.id in done),
        greyed_mixes=tuple(m.id for m in save.mixes if greyed(save, rules, m.id)),
        chips=shown_chips(save, rules), chips_seen=tuple(c.id for c, seen in zip(rules.chips, save.chips_seen) if seen),
        unlocked=_unlocked(save, rules), runs_out_at=_runs_out_at(save, rules, ledger),
        all_covered=all_covered(save, rules), ended_at=save.ended_at,
        running_mix=running_mix_id(save, rules), mix_order=mix_order(save, rules), orders_on=tuple(when_latch(on) for on in save.latches),
        order_states=order_states(save, rules), offers=_offers(save, rules),
        fights=fight_views(save, rules), order_blocked=order_blocked(save, rules),
        running_town_mix=running_town_mix_id(save, rules), town_mix_order=town_mix_order(save, rules),
        held=held_views(save, rules), order_guards=order_guards(save, rules), order_doing=order_doing(save, rules),
    )


def ledger(save: Save, rules: Rules) -> tuple[LedgerLine, ...]:
    """View.ledger alone, for a reader that needs no other part of the read model."""
    return _ledger(save, rules, running(save, rules))


def _ledger(save: Save, rules: Rules, now: Running) -> tuple[LedgerLine, ...]:
    lines: list[LedgerLine] = []
    for d in rules.stores:
        if not is_unlocked(save, rules, Unlock(UnlockKind.STORE, d.id)):
            continue
        parts = tuple(Contribution(a, c) for a, c in contributions(save, rules, now, d.id))
        seg = store_segment(save, rules, d.id)
        cap = store_cap(save, rules, d.id)
        lines.append(LedgerLine(
            d.id, seg, sum(c.per_hour for c in parts), parts,
            reach_time(seg, 0) if seg.rate < 0 or seg.start_value == 0 else None,
            reach_time(seg, cap) if seg.rate > 0 or seg.start_value == cap else None,
            seg.rate < 0, covered(save, rules, d.id), starved(save, rules, d.id), cap,
            min((p.resume_at for p in save.pauses if p.store == d.id), default=None),
            tuple(PausedDrain(r, c, at) for r, c, at in paused_drains(save, rules, d.id))))
    return tuple(lines)


def _runs_out_at(save: Save, rules: Rules, ledger: tuple[LedgerLine, ...]) -> int | None:
    mix = running_mix_id(save, rules)
    if mix is None or greyed(save, rules, mix):
        return None
    ix = index(rules)
    costed = {st for s in flatten_shares(save.mixes, mix) for st in card_costs(ix.cards[s.card])}
    return min((t for ln in ledger if ln.falling and ln.store in costed and (t := ln.empties_at) is not None),
               default=None)


def _skills(save: Save, rules: Rules) -> tuple[SkillBar, ...]:
    return tuple(skill_bar(save, rules, st) for d, st in zip(rules.skills, save.skills)
                 if is_unlocked(save, rules, Unlock(UnlockKind.SKILL, d.id)))


def _standing(save: Save, rules: Rules, now: Running) -> tuple[StandingBar, ...]:
    return tuple(StandingBar(a.id, now.runs[a.id].kind) for a in unlocked_standing(save, rules))


def lane_bars(save: Save, rules: Rules) -> tuple[LaneBar, ...]:
    """View.lanes alone, for a reader that needs no other part of the read model."""
    bars: list[LaneBar] = []
    ix = index(rules)
    taken = taken_roles(save, rules)
    for ls in save.lanes:
        if not _lane_shown(save, rules, ls.lane) or is_left(save, ls.lane):
            continue
        mark = (ls.own_split or ls.lane in taken) if ls.lane in ix.ruled and ls.lane not in ix.pooled else None
        seg = None if ls.card is None else work_segment(save, ls.card)
        ends = None if ls.card is None or seg is None else landing(save, rules, ls.card, None if seg.limit is None else reach_time(seg, seg.limit))
        bars.append(LaneBar(ls.lane, ls.card, ends, lane_order(save, rules, ls.lane), mark, sole_card(save, rules, ls.lane)))
    return tuple(bars)


def _lane_shown(save: Save, rules: Rules, lane: LaneId) -> bool:
    """HANDS always; another lane once a card on it is unlocked."""
    return lane == HANDS or any(c.lane == lane and is_unlocked(save, rules, Unlock(UnlockKind.CARD, c.id))
                                for c in rules.cards)


def _offers(save: Save, rules: Rules) -> tuple[OfferView, ...]:
    return tuple(_offer(save, rules, o) for o in rules.offers if is_shown(save, rules, o.id))


def _offer(save: Save, rules: Rules, o: OfferDef) -> OfferView:
    given = answer_given(save, rules, o.id)
    return OfferView(o.id, given, tuple(
        AnswerView(a.id, card := answer_card(a), None if card is None else tap_seconds(save, rules, card),
                   () if given else answer_shifts(save, rules, a)) for a in o.answers))


def _unlocked(save: Save, rules: Rules) -> tuple[Unlock, ...]:
    """save.unlocked, or with no opening every id of the rules, every offer and every feature in the vocabulary, with
    the answered and answer unlocks save.unlocked holds."""
    if rules.opening is not None:
        return save.unlocked
    ix = index(rules)
    every = [Unlock(UnlockKind.ACTION, a) for a in ix.standing] + [Unlock(UnlockKind.CARD, c) for c in ix.cards]
    every += [Unlock(UnlockKind.SKILL, s) for s in ix.skill_pos] + [Unlock(UnlockKind.STORE, s) for s in ix.stores]
    every += [Unlock(UnlockKind.CHIP, c) for c in ix.chips] + [Unlock(UnlockKind.FEATURE, f) for f in features(rules)]
    every += [Unlock(UnlockKind.OFFER, o) for o in ix.offers] + [u for u in save.unlocked if u.kind in PRESENT_ONLY]
    return tuple(sorted(every, key=unlock_key))


def _card_view(save: Save, rules: Rules, now: Running, mixed: dict[CardId, tuple[int, Run]], c: CardDef) -> CardView:
    ls = lane_state(save, c.lane)
    by = _run_by(save, c, ls.card == c.id)
    share, run = _mix_share(save, rules, now, mixed, c.id)
    bar = work_segment(save, c.id)
    total = c.work_s * BP
    gained = mix_gains(save, rules).get(c.id, ())
    return CardView(
        card=c.id, completions=completions(save, rules, c.id), cap=effective_cap(save, rules, c.id), bar=bar,
        bar_total=total, by=by, completes_at=landing(save, rules, c.id, _completes_at(bar, by, total)),
        share_bp=share - sum(g.share_bp for g in gained), run=run,
        blocker=blocker(save, rules, c.id), tap_s=tap_seconds(save, rules, c.id), needs=_needs(save, rules, c),
        cuts_in=cuts_in(save, rules, c.id), speed=tap_work_speed(save, rules, c.id),
        spent_store=mixed[c.id][1].store if run is RunKind.SPENT else None, gained=gained, crew=group_crew(save, rules, c.lane),
        full_store=_full_store(mixed, c, run), held_by=held_by(save, rules, c.id))


def _full_store(mixed: dict[CardId, tuple[int, Run]], c: CardDef, run: RunKind | None) -> StoreId | None:
    """The store a full pause stopped the card on: a paused run on a store the card makes (design/cards/full-output.txt, "FULL OUTPUT")."""
    store = mixed[c.id][1].store if run is RunKind.PAUSED else None
    return store if store is not None and store in card_makes(c) else None


def _run_by(save: Save, c: CardDef, tapped: bool) -> RunBy | None:
    if tapped:
        return RunBy.TAP
    return RunBy.MIX if work_segment(save, c.id).rate > 0 else None


def _completes_at(bar: Segment, by: RunBy | None, total: int) -> int | None:
    """A tap's landing: it keeps its speed and a rule waits for it (design/orders/cure-cut-in.txt, "CURE CUT-IN"). A share claims none: a
    rule that takes the hands yields the mix, so its segment does not hold to its landing."""
    if by is not RunBy.TAP:
        return None
    return reach_time(bar, (bar.start_value // total + 1) * total)


def _mixed(save: Save, rules: Rules) -> dict[CardId, tuple[int, Run]]:
    """Each card of the flattened running mixes (the hands' then the town's) with its share and how it runs there."""
    return {c: (share, run) for c, share, run in (*mix_entries(save, rules), *town_entries(save, rules))}


def _mix_share(save: Save, rules: Rules, now: Running, mixed: dict[CardId, tuple[int, Run]], card: CardId
               ) -> tuple[int, RunKind | None]:
    """The card's share in the flattened running mix (the hands' or the town's, `mixed`) and how it runs there; a
    tap's own entry is the mix's, yielded."""
    if card not in mixed:
        return 0, None
    share, run = mixed[card]
    live: Run | None = now.runs.get(card)
    return share, (live if live is not None and lane_state(save, index(rules).cards[card].lane).card != card
                   else run).kind


def _needs(save: Save, rules: Rules, c: CardDef) -> tuple[Need, ...]:
    want: dict[StoreId, int] = {s: q for s, q in input_whole(save, rules, c) if q > 0}
    for cond in c.requires:
        if (need := store_need(cond)) is not None:
            want[need[0]] = max(want.get(need[0], 0), need[1])
    taken = card_costs(c)
    resume: set[StoreId] = set()
    for p in save.pauses:   # a dry pause refuses a tap until its store is back at the resume level, so the face draws it
        if p.runner == c.id and p.store in taken:
            if p.resume_at > want.get(p.store, 0):
                resume.add(p.store)
            want[p.store] = max(want.get(p.store, 0), p.resume_at)
    return tuple(Need(s, q, store_segment(save, rules, s), s in resume) for s, q in want.items())
