"""Every action but an answer: whether it can be done now, and doing it. An action is applied whole or refused, and `doing` is the ONE
table of who does which."""
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace

from ..design.cards import ByParty, Card, SetTo
from ..design.catalogue import Catalogue
from ..design.evaluate import first
from ..design.ids import OPENING, PLAYER, BillId, CrewId, PersonId
from ..economy import orders
from ..economy.bill.paying import Paid, lacking
from ..economy.bill.prices import by_hand, on_list, price, reordered
from ..economy.cardlife.parties import comes_off
from ..economy.cardlife.standing import can_rule, one_place
from ..economy.cards import is_open, state_of
from ..economy.crews_mixes import lends
from ..economy.hands.by_share import lent
from ..economy.hands.mixes import retired_in, shares_of
from ..economy.hands.people import crews_now, day_key, in_town
from ..economy.limits.asked import rule_fits, until_fits
from ..economy.stages import between, finished, mixable, taps
from ..economy.state import CardShare, Mix, MixShare, PartyRule, Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..economy.steps import Change, Chosen, Sent
from ..economy.stores import Town
from ..engine.core.ids import CardId, MixId
from ..story import steps
from . import answers, sharing
from .actions import (Action, ChangeSetting, DeleteMix, GiveAnswer, OrderList, PayBill, PlacePerson, Refusal, RunMix, SaveMix, SceneShown, Send, SetOrder,
                      SetQueue, SetRules, SizeCarts, SplitStore, StartShare, Why)
from .answers import Given
from .calendar import since
from .going import kept
from .joint import facts_of, settled
from .known import Seam
from .save import Save
from .show.desk import desk
from .show.own import own_words
from .show.party import unnamed
from .show.places.carts import offered
from .show.picked import lacks, picked
from .town.telling import read
from .work import Queueing, queues_as

WHOLE = 10_000
MOST_QUEUED = 64
"""As many as main's queue takes (its api/limits.py, MAX_QUEUE)."""


def do(save: Save, catalogue: Catalogue, action: Action, seam: Seam) -> Given | Refusal:
    """`save` has been brought up to now and visited. What begins at this very instant because of it is `going.here`'s."""
    match action:
        case GiveAnswer():
            return answers.give(save, catalogue, action, seam)
        case SceneShown():
            return _shown(save, catalogue, action, seam)
        case ChangeSetting():
            return _setting(save, catalogue, action, seam)
        case StartShare():
            return sharing.started(save, catalogue, action, seam, do)
        case _:
            town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
            asked = change(save, catalogue, town, action, seam)
            if not isinstance(asked, Refusal) and lends(town, asked):
                asked = Refusal(Why.NOT_OFFERED)
            if isinstance(asked, Refusal):
                return unnamed(asked, desk(save, catalogue, seam).met) if asked.people else asked
            return _applied(save, catalogue, asked, seam)


def _applied(save: Save, catalogue: Catalogue, change: Change, seam: Seam) -> Given:
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), (change,))
    return Given(kept(replace(save, economy=step.economy), catalogue, step, seam), ())


type _Order = Send | SaveMix | DeleteMix | RunMix | SetRules | SetQueue | PlacePerson | SplitStore | SetOrder | PayBill | SizeCarts


def change(save: Save, catalogue: Catalogue, town: Town, action: _Order, seam: Seam) -> Change | Refusal:
    """What the economy is to do for it, or why not. `town` is `save`'s."""
    match action:
        case Send():
            return _sent(catalogue, town, action)
        case SaveMix():
            return _mix(catalogue, town, action)
        case DeleteMix(mix):
            if any(isinstance(entry, QueuedMix) and entry.mix == mix for entry in town.economy.orders.queue):
                return Refusal(Why.QUEUED)
            return orders.MixDeleted(mix) if _has(town, mix) else Refusal(Why.GONE)
        case RunMix(who, mix):
            if not _has(town, mix) or not _here(town, who):
                return Refusal(Why.GONE)
            return Refusal(Why.GREYED) if retired_in(town, mix) else orders.MixRun(day_key(town, who), mix)
        case SetRules():
            return _rules(town, action)
        case SetQueue():
            return _queue(catalogue, town, action)
        case PlacePerson(person, crew):
            crews = crews_now(town)
            if person not in in_town(town) or crew not in crews:
                return Refusal(Why.GONE)
            return orders.Placed(person, crew) if person in crews[crew] else Refusal(Why.NOT_OFFERED)
        case SplitStore():
            return _split(save, catalogue, action, seam)
        case SetOrder():
            return _ordered(catalogue, town, action)
        case PayBill(line):
            return _paid(town, line)
        case SizeCarts(small):
            return orders.CartsSized(small) if offered(catalogue, town.facts) else Refusal(Why.GONE)


def _ruled(catalogue: Catalogue, town: Town, sent: tuple[PartyRule, ...]) -> Change | Refusal:
    """The page sends the rules on screen, so one of a card that isn't open now stays as it is."""
    if not can_rule(town.facts):
        return Refusal(Why.GONE)
    for_cards = [rule.card for rule in sent]
    if len(set(for_cards)) < len(sent):
        return Refusal(Why.BAD_SHAPE)
    saved = town.economy.orders.parties
    for rule in _added(sent, saved):
        card = catalogue.cards.get(rule.card) if rule.card else None
        if rule.card and (card is None or not is_open(town, card)):
            return Refusal(Why.GONE)
        if card and not one_place(town, card):
            return Refusal(Why.NOT_OFFERED)
    unseen = (rule for rule in saved if rule.card and rule.card not in for_cards and not is_open(town, catalogue.cards[rule.card]))
    return orders.PartiesRuled((*sent, *unseen))


def _ordered(catalogue: Catalogue, town: Town, action: SetOrder) -> Change | Refusal:
    if action.which is OrderList.PARTIES:
        return _ruled(catalogue, town, tuple(rule for rule in action.order if isinstance(rule, PartyRule)))
    if action.which is not OrderList.BILL:
        return Refusal(Why.NOT_BUILT)
    lines = {str(line.id): line for line in on_list(town)}
    given = [str(name) for name in action.order]
    if len(set(given)) < len(given):
        return Refusal(Why.BAD_SHAPE)
    if not given or lines.keys() != set(given):
        return Refusal(Why.GONE)
    return orders.BillOrdered(reordered(town, tuple(lines[name] for name in given)))


def _paid(town: Town, name: BillId) -> Change | Refusal:
    line = next((line for line in on_list(town) if line.id == name and by_hand(town, line)), None)
    if line is None:
        return Refusal(Why.GONE)
    short = lacking(town, line, price(town, line))
    return Refusal(Why.SHORT, short=tuple(short.items())) if short else Paid(line)


def _shown(save: Save, catalogue: Catalogue, action: SceneShown, seam: Seam) -> Given | Refusal:
    scene = next((s for s in save.story.unshown if s.beat == action.beat), None)
    if scene is None:
        return Refusal(Why.GONE)
    told = steps.shown(save.story, catalogue, facts_of(save, catalogue, seam), action.beat, since(save.calendar))
    page = read(save.page, scene, told.story.unread)
    return Given(settled(replace(save, story=told.story, page=page), catalogue, seam), told.lines)


def _setting(save: Save, catalogue: Catalogue, action: ChangeSetting, seam: Seam) -> Given | Refusal:
    card, facts = catalogue.cards.get(action.card), facts_of(save, catalogue, seam)
    if card is None or finished(state_of(save.economy, card.id), card) or not facts.holds(card.when):
        return Refusal(Why.GONE)
    setting = next((s for s in card.settings if s.state == action.state), None)
    if setting is None:
        return Refusal(Why.GONE)
    if not any(value == action.value and type(value) is type(action.value) for value in first(setting.values, facts.holds) or ()):
        return Refusal(Why.NOT_OFFERED)
    told = steps.put(save.story, catalogue, facts, {action.state: SetTo(action.value)}, since(save.calendar))
    return _applied(settled(replace(save, story=told.story), catalogue, seam), catalogue, Chosen(card.id, action.state), seam)


def _sent(catalogue: Catalogue, town: Town, action: Send) -> Change | Refusal:
    card = catalogue.cards.get(action.card)
    if card is None or not is_open(town, card):
        return Refusal(Why.GONE)
    if isinstance(card.doer, ByParty) and not card.at_share:
        return _party(town, card, card.doer, action.people)
    if action.people:
        return Refusal(Why.BAD_SHAPE)
    return (lacks(town, card) or Sent(card.id)) if _can_tap(town, card) else Refusal(Why.GONE)


def _party(town: Town, card: Card, doer: ByParty, people: tuple[PersonId, ...]) -> Change | Refusal:
    if not people and comes_off(town, card):
        return Sent(card.id)
    got = picked(town, card, people)
    if isinstance(got, Refusal):
        return got
    state = state_of(town.economy, card.id)
    if not people and card.stages is None and state.trip and got.now.unsent:
        return Refusal(Why.GONE)
    if got.refusal is None and not people and doer.least and state.next_party is not None:
        return Refusal(Why.PARTY_SIZE)
    return got.refusal or Sent(card.id, people)


def _can_tap(town: Town, card: Card) -> bool:
    state = state_of(town.economy, card.id)
    return taps(card, town.facts) and between(state, card) and not state.tapped or lent(state, card, town.facts)


def _has(town: Town, mix: MixId) -> bool:
    return any(m.id == mix for m in town.economy.mixes)


def _here(town: Town, who: PersonId | CrewId) -> bool:
    return who == PLAYER or who in in_town(town) or who in crews_now(town)


def _mix(catalogue: Catalogue, town: Town, action: SaveMix) -> Change | Refusal:
    """A card that isn't open can stay in a mix that has it, but not come into one."""
    was = next((m for m in town.economy.mixes if m.id == action.mix), None)
    name = action.name if action.name is not None else was.name if was else "" if town.economy.mixes else own_words(catalogue).get("first_mix", "")
    inside = [part.card if isinstance(part, CardShare) else part.mix for part in action.parts]
    mixes = {m.id: m.parts for m in town.economy.mixes} | {action.mix: action.parts}
    if len(set(inside)) < len(inside) or any(p.share_bp <= 0 for p in action.parts) or sum(p.share_bp for p in action.parts) > WHOLE:
        return Refusal(Why.BAD_SHAPE)
    if any(isinstance(p, MixShare) and (p.mix not in mixes or _holds(mixes, p.mix, action.mix)) for p in action.parts):
        return Refusal(Why.BAD_SHAPE)
    kept = {p.card for p in (was.parts if was else ()) if isinstance(p, CardShare)}
    for part in action.parts:
        if isinstance(part, CardShare) and part.card not in kept:
            card = catalogue.cards.get(part.card)
            if card is None or not mixable(state_of(town.economy, card.id), card) or not town.facts.holds(card.when):
                return Refusal(Why.GONE)
    return orders.MixSaved(Mix(action.mix, name, action.parts))


def _holds(mixes: dict[MixId, tuple[CardShare | MixShare, ...]], mix: MixId, sought: MixId) -> bool:
    """`sought` is `mix` or somewhere inside it. The saved mixes have no circle but one that goes through `sought`."""
    return mix == sought or any(_holds(mixes, p.mix, sought) for p in mixes.get(mix, ()) if isinstance(p, MixShare))


def _added[Row](sent: Iterable[Row], saved: Iterable[Row]) -> tuple[Row, ...]:
    """The rows that the save doesn't have, a row sent more often than it is saved among them. Only these are checked: the page sends
    whole lists, so a saved row is never refused, whatever is on screen or whatever hour it is."""
    return tuple((Counter(sent) - Counter(saved)).elements())


def _uncounted(entry: Queued) -> Queued:
    """A run's `done` is the game's count and no part of what the player asked for."""
    return replace(entry, done=0) if isinstance(entry, QueuedRun) else entry


def _rules(town: Town, action: SetRules) -> Change | Refusal:
    who = day_key(town, action.who)
    was = town.economy.days.get(who)
    added = _added(action.rules, was.rules if was else ())
    if not _here(town, action.who) or not all(isinstance(rule, TapRule) or _has(town, rule.mix) for rule in added):
        return Refusal(Why.GONE)
    if why := next((why for rule in added if isinstance(rule, TapRule) and (why := _shut(town, rule.card, action.who))), None):
        return Refusal(why)
    if not all(rule_fits(town, rule) for rule in added):
        return Refusal(Why.BAD_SHAPE)
    return orders.RulesSet(who, action.rules)


def _queue(catalogue: Catalogue, town: Town, action: SetQueue) -> Change | Refusal:
    queue = action.queue
    if len(queue) > MOST_QUEUED:
        return Refusal(Why.QUEUE_FULL)
    for entry in _added(map(_uncounted, queue), map(_uncounted, town.economy.orders.queue)):
        if isinstance(entry, QueuedTap | QueuedRun):
            if why := _shut(town, entry.card, PLAYER):
                return Refusal(why)
            if queues_as(catalogue.cards[entry.card], town.facts) is not (Queueing.RUN if isinstance(entry, QueuedRun) else Queueing.TAP):
                return Refusal(Why.BAD_SHAPE)
        elif not _has(town, entry.mix):
            return Refusal(Why.GONE)
        elif any(catalogue.cards[card].stretch != OPENING for card in shares_of(town, entry.mix)):
            return Refusal(Why.NOT_OPENING)
        elif not until_fits(town, entry.until):
            return Refusal(Why.BAD_SHAPE)
    if not action.tapped:
        return orders.QueueSet(queue)
    if not queue or not isinstance(queue[0], QueuedRun):
        return Refusal(Why.BAD_SHAPE)
    return lacks(town, catalogue.cards[queue[0].card]) or orders.QueueSet(queue, starts=True)


def _shut(town: Town, name: CardId, who: PersonId | CrewId) -> Why | None:
    """Why the queue or a rule can't tap that card. None: it `queues_as` something, for the player."""
    card = town.plan.catalogue.cards.get(name)
    if card is None:
        return Why.UNKNOWN_CARD
    if card.stretch != OPENING:
        return Why.NOT_OPENING
    return None if who == PLAYER and queues_as(card, town.facts) else Why.GONE


def _split(save: Save, catalogue: Catalogue, action: SplitStore, seam: Seam) -> Change | Refusal:
    parts = dict(action.shares_bp)
    if len(parts) < len(action.shares_bp) or any(bp < 0 for bp in parts.values()) or sum(parts.values()) > WHOLE:
        return Refusal(Why.BAD_SHAPE)
    users = seam.users(save.economy, catalogue, facts_of(save, catalogue, seam), action.store) | set(save.economy.orders.splits.get(action.store, ()))
    if action.store not in catalogue.stores or not parts.keys() <= users:
        return Refusal(Why.GONE)
    return orders.StoreSplit(action.store, parts)
