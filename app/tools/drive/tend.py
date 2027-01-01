"""The town set up for the time away: parties sent, the player's own rules, Next filled up to the next visit."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ashfall_app.design.cards import ByParty
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.state import AmountMark, CardShare, MixRule, OnStore, Queued, QueuedRun, QueuedTap, ShareMark, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game import actions as a
from ashfall_app.game.screen import CardView, View
from ashfall_app.game.show.picked import could_go
from ashfall_app.game.work import JobOrder, Queueing

from .see import goal_cards, leads, makers, picks, press, rows, short, toward

if TYPE_CHECKING:
    from .policy import Policy
    from .visit import Visit

NEXT_ROWS = 6
MOST_TIMES = 500


def send_parties(visit: Visit) -> None:
    for card in visit.town.view().cards:
        known = visit.town.catalogue.cards[card.card]
        rule = known.doer
        if not card.most or card.out or card.back_at is not None or not isinstance(rule, ByParty) or known.at_share:
            continue
        boards = {p: visit.town.party(card.card, (p,)) for p in could_go(rule)}
        here = tuple(p for p, board in boards.items() if not isinstance(board, a.Refusal) and not (board.refusal and board.refusal.people))
        parties: list[tuple[PersonId, ...]] = [tuple(card.usual), tuple(card.if_empty.people) if card.if_empty else (), here[:card.most], here[:card.least]]
        for people in dict.fromkeys(p for p in parties if p):
            if visit.act(a.Send(card.card, people)):
                visit.pause(2)
                break
        else:
            visit.refused.append(card.card)


def order_jobs(visit: Visit) -> None:
    """The plus of a goal's job that Next doesn't take, a crew's."""
    for card in goal_cards(visit.town.view()):
        if card.job_order is JobOrder.OPEN and visit.act(a.OrderJob(card.card, True)):
            visit.pause(2)


def set_rules(visit: Visit) -> None:
    view, policy = visit.town.view(), visit.policy
    if all(s.screen.value != "rules" for s in view.screens):
        return
    _change_rules(visit)
    _need_rules(visit)
    for store in map(StoreId, policy.own_rules):
        view = visit.town.view()
        day = view.days[0]
        found = next((s for s in view.stores if s.store == store), None)
        if found is None or any(isinstance(r.when, OnStore) and r.when.store == store for r in day.rules):
            continue
        when = OnStore(store, False, AmountMark(QUANTITY_SCALE), ShareMark(10_000) if found.cap else AmountMark(2 * QUANTITY_SCALE))
        ours = tuple(r for r in day.rules if not isinstance(r.when, OnStore) or str(r.when.store) in policy.own_rules)
        rest = tuple(r for r in day.rules if r not in ours)
        for card in sorted(makers(view, [store]), key=lambda x: str(x.card) not in policy.prefer):
            if card.queue_as is not None:
                if visit.act(a.SetRules(PLAYER, (*ours, TapRule(when, card.card), *rest))):
                    break
            elif card.mixable:
                mix = MixId(f"r_{store}")
                if visit.act(a.SaveMix(mix, (CardShare(card.card, 10_000),), str(mix))) and visit.act(
                        a.SetRules(PLAYER, (*day.rules, MixRule(when, mix)))):
                    break


def _need_rules(visit: Visit) -> None:
    """The rule that the page offers for a need that is felt, where none of the player's is on that need yet."""
    for new in [f.new_rule for f in visit.town.view().felt if visit.policy.need_rules and f.new_rule is not None]:
        rules = visit.town.view().days[0].rules
        if all(r.when != new.when for r in rules):
            visit.act(a.SetRules(PLAYER, (new, *rules)))


def _change_rules(visit: Visit) -> None:
    """The rules the policy takes off, and those it lets go sooner."""
    rules, off, until = visit.town.view().days[0].rules, visit.policy.rules_off, visit.policy.rules_until
    want = tuple(
        replace(r, when=replace(r.when, until=ShareMark(until[str(r.when.store)])))
        if isinstance(r.when, OnStore) and str(r.when.store) in until else r
        for r in rules if not (isinstance(r.when, OnStore) and str(r.when.store) in off))
    if want != tuple(rules):
        visit.act(a.SetRules(PLAYER, want))


def waiting_goals(policy: Policy, view: View) -> list[CardView]:
    """The goal's jobs that wait in Next for a store, where the player leaves them there."""
    if not policy.queue_goal:
        return []
    return [x for x in goal_cards(view) if x.queue_as is not None and short(x)]


def _queued(card: CardView) -> Queued:
    return QueuedRun(card.card) if card.queue_as == Queueing.RUN else QueuedTap(card.card)


def _add_waiting(visit: Visit) -> None:
    for card in waiting_goals(visit.policy, visit.town.view()):
        have = rows(visit.town.view())
        if card.may_queue and not card.in_next and len(have) < NEXT_ROWS:
            visit.act(a.SetQueue((*have, _queued(card))))


def mixed(visit: Visit) -> bool:
    """The player's hands go by a mix whenever Next is through."""
    return visit.policy.mixes and visit.town.view().days[0].active is not None


def _picks(view: View, refused: list[CardId], mixed: bool) -> list[CardView]:
    """What leads to a job whose send was refused, then the rest, which a mix sees to where there is one."""
    first = [y for x in view.cards if x.card in refused for y in toward(view, x)]
    return list({x.card: x for x in (*first, *(leads(view) if mixed else picks(view)))}.values())


def fill_next(visit: Visit, clear_only: bool = False) -> None:
    """Up to six jobs that can start, the runs pressed as often as they fit before the next visit."""
    queued = rows(visit.town.view())
    waits = {x.card for x in waiting_goals(visit.policy, visit.town.view())}
    keep = tuple(e for e in queued if getattr(e, "answered", False) or getattr(e, "before_rules", False)
                 or not isinstance(e, QueuedRun | QueuedTap) or e.card in waits)
    if keep != queued:
        visit.act(a.SetQueue(keep))
    if clear_only:
        return
    _add_waiting(visit)
    for pick in [x.card for x in _picks(visit.town.view(), visit.refused, mixed(visit))]:
        view = visit.town.view()
        card = next((x for x in view.cards if x.card == pick), None)
        have = rows(view)
        if len(have) >= NEXT_ROWS:
            break
        if card is None or card.in_next or card.queue_as is None:
            continue
        if card.may_queue:
            visit.act(a.SetQueue((*have, _queued(card))))
        elif card.queue_as.value == "run" and not have:
            visit.act(press(view, card))
    _repeat_next(visit)


def _repeat_next(visit: Visit) -> None:
    view = visit.town.view()
    goal = {x.card for x in goal_cards(view)}
    waits = {x.card for x in waiting_goals(visit.policy, view)}
    builds = {x.card for x in view.cards if x.stages is not None}
    runs = [(r.entry, r.left_s) for r in view.queue.rows
            if isinstance(r.entry, QueuedRun) and r.left_s and not r.lacks and (not mixed(visit) or r.entry.card in builds)]
    if not runs:
        share = 0.0
    else:
        share = (visit.next_at - visit.now) / len(runs)
    eases = {i for f in view.felt for i in f.helps}
    times = {e.card: 1 if e.card in eases else max(e.times, min(MOST_TIMES, int(share / (left / e.times)) + 1)) for e, left in runs}

    queued = rows(view)
    want = tuple(
        replace(e, times=times[e.card]) if isinstance(e, QueuedRun) and e.card in times
        else replace(e, times=visit.policy.goal_taps) if isinstance(e, QueuedTap) and e.card in goal and e.card not in waits else e
        for e in queued)
    if want != queued:
        visit.act(a.SetQueue(want))
