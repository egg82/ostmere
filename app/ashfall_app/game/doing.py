"""Every action but an answer: whether it can be done now, and doing it. An action is applied whole or refused, and `doing` is the ONE
table of who does which."""
from dataclasses import replace

from ..design.cards import ByParty, Card, SetTo
from ..design.catalogue import Catalogue
from ..design.conditions import Fact
from ..design.evaluate import first
from ..design.ids import PLAYER, BillId, PersonId
from ..economy import orders
from ..economy.bill import lowered
from ..economy.bill.paying import Paid, lacking
from ..economy.bill.prices import by_hand, on_list, price, reordered
from ..economy.cardlife.parties import comes_off
from ..economy.cardlife.standing import can_rule
from ..economy.cardlife.theirs import only_one
from ..economy.cards import is_open, state_of
from ..economy.crews_mixes import lends
from ..economy.hands.by_share import lent
from ..economy.hands.cut_in import busy_with
from ..economy.hands.mixes import retired_in, spare
from ..economy.hands.people import crews_now, day_key
from ..economy.limits.held import draining
from ..economy.loads.lying import by_load
from ..economy.settling.notch import steps_of
from ..economy.stages import between, counts_taps, takes_hands, takes_settings, taps
from ..economy.placing.party_waits import goes_again_with
from ..economy.state import QueuedMix
from ..economy.steps import Change, Chosen, Sent
from ..economy.stores import Town
from ..engine.core.ids import StoreId
from ..story import steps
from . import answers, sharing
from .actions import (Action, ChangeSetting, DeleteMix, DropMix, GiveAnswer, OrderJob, OrderList, PayBill, PlacePeople, Refusal, RunMix, SaveMix, SceneShown, Send, SetOrder, SetPartyRule,
                      SetQueue, SetRules, SizeCarts, SplitStore, FeedStore, StartShare, SaveOwn, NameTownMix, DeleteTownMix,
                      NewTownMix, Why)
from .answers import Given
from .calendar import since
from .going import kept
from .joint import facts_of, settled
from .known import Seam
from .save import Save
from .sharing.asked import has, here, mix_asked, queue_asked, rules_asked
from .sharing.town_mixes import can_not_move, town_mix_asked
from .show.desk import desk
from .show.head.drains import drains
from .show.party import unnamed
from .show.places.carts import offered
from .show.picked import load_lacks, once_home, picked, tap_lacks
from .work import JobOrder, order_of
from .town.telling import read

WHOLE = 10_000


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
        case SaveOwn():
            return sharing.saved_own(save, catalogue, action, seam, do)
        case NewTownMix():
            return sharing.new_town(save, catalogue, action, seam, do)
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


type _Order = Send | OrderJob | SaveMix | DeleteMix | DropMix | RunMix | SetRules | SetQueue | PlacePeople | NameTownMix | DeleteTownMix | SplitStore | FeedStore | SetOrder | SetPartyRule | PayBill | SizeCarts


def change(save: Save, catalogue: Catalogue, town: Town, action: _Order, seam: Seam) -> Change | Refusal:
    """What the economy is to do for it, or why not. `town` is `save`'s."""
    match action:
        case Send():
            return _sent(catalogue, town, action)
        case OrderJob():
            return _job_ordered(catalogue, town, action)
        case SaveMix():
            return mix_asked(catalogue, town, action)
        case DeleteMix(mix):
            if any(isinstance(entry, QueuedMix) and entry.mix == mix for entry in town.economy.orders.queue):
                return Refusal(Why.QUEUED)
            return orders.MixDeleted(mix) if has(town, mix) else Refusal(Why.GONE)
        case DropMix(mix):
            return orders.MixDeleted(mix) if spare(town.economy, mix) else Refusal(Why.GONE)
        case RunMix(who, mix) if mix is not None:
            if not has(town, mix) or not here(town, who):
                return Refusal(Why.GONE)
            if can_not_move(town, who):
                return Refusal(Why.NOT_OFFERED)
            return Refusal(Why.GREYED) if retired_in(town, mix) else orders.MixRun(day_key(town, who), mix)
        case RunMix(who):
            # the player and a crew have no town's work to go back to
            if who == PLAYER or who in crews_now(town) or not here(town, who):
                return Refusal(Why.GONE)
            return orders.MixRun(day_key(town, who), None)
        case SetRules():
            return rules_asked(town, action)
        case SetQueue():
            return queue_asked(catalogue, town, action)
        case PlacePeople() | NameTownMix() | DeleteTownMix():
            return town_mix_asked(town, action)
        case SplitStore():
            return _split(save, catalogue, action, seam)
        case FeedStore():
            return _fed(save, catalogue, town, action, seam)
        case SetOrder():
            return _ordered(town, action)
        case SetPartyRule(rule):
            return orders.PartyRuled(rule) if can_rule(town.facts) else Refusal(Why.GONE)
        case PayBill(line):
            return _paid(town, line)
        case SizeCarts(small):
            return orders.CartsSized(small) if offered(catalogue, town.facts) else Refusal(Why.GONE)


def _ordered(town: Town, action: SetOrder) -> Change | Refusal:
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
    if card is None or not takes_settings(state_of(save.economy, card.id), card, facts):
        return Refusal(Why.GONE)
    setting = next((s for s in card.settings if s.state == action.state), None)
    if setting is None:
        return Refusal(Why.GONE)
    if not any(value == action.value and type(value) is type(action.value) for value in first(setting.values, facts.holds) or ()):
        return Refusal(Why.NOT_OFFERED)
    line, sets, cost = lowered.line_of(catalogue, action.state), {action.state: SetTo(action.value)}, dict[StoreId, int]()
    if line is not None and facts.value((Fact.STATE, action.state)) != action.value:
        town = seam.town(save.economy, catalogue, facts)
        asked = lowered.raising(town, line, action.value)
        if short := lacking(town, line, asked):
            return Refusal(Why.SHORT, short=tuple(short.items()))
        sets, cost = {**lowered.over(town, line), **sets}, dict(asked.stores)
    told = steps.put(save.story, catalogue, facts, sets, since(save.calendar))
    return _applied(settled(replace(save, story=told.story), catalogue, seam), catalogue, Chosen(card.id, action.state, cost), seam)


def _sent(catalogue: Catalogue, town: Town, action: Send) -> Change | Refusal:
    card = catalogue.cards.get(action.card)
    if card is not None and by_load(card):
        return Refusal(Why.BAD_SHAPE) if action.people else load_lacks(town, card) or Sent(card.id)
    if card is None or not is_open(town, card):
        return Refusal(Why.GONE)
    if isinstance(card.doer, ByParty) and not card.at_share:
        return _party(town, card, card.doer, action.people)
    if action.people:
        return Refusal(Why.BAD_SHAPE)
    return (tap_lacks(town, card) or Sent(card.id)) if _can_tap(town, card) else Refusal(Why.GONE)


def _job_ordered(catalogue: Catalogue, town: Town, action: OrderJob) -> Change | Refusal:
    card = catalogue.cards.get(action.card)
    if card is None or not is_open(town, card) or order_of(town, card) is not (JobOrder.OPEN if action.stands else JobOrder.STANDS):
        return Refusal(Why.GONE)
    if not action.stands:
        return orders.TakenBack(card.id)
    if isinstance(card.doer, ByParty):
        return _party(town, card, card.doer, goes_again_with(town, card))
    why = tap_lacks(town, card)
    return Sent(card.id) if why is None or why.why is Why.SHORT else why


def _party(town: Town, card: Card, doer: ByParty, people: tuple[PersonId, ...]) -> Change | Refusal:
    if not people and comes_off(town, card):
        return Sent(card.id)
    if not people and (one := only_one(town, card)):
        people = (one,)
    got = picked(town, card, people)
    if isinstance(got, Refusal):
        return got
    state = state_of(town.economy, card.id)
    if not people and card.stages is None and state.trip and got.now.unsent:
        return Refusal(Why.GONE)
    if got.refusal is None and not people and doer.least and state.next_party is not None:
        return Refusal(Why.PARTY_SIZE)
    return Sent(card.id, people) if got.refusal is None or once_home(town, card, got) else got.refusal


def _can_tap(town: Town, card: Card) -> bool:
    state = state_of(town.economy, card.id)
    if busy_with(town) == card.id and counts_taps(card, town.facts):
        return card.stages is None or steps_of(town, card) is not None or state.stage + 1 < card.stages
    return taps(card, town.facts) and between(state, card) and (not state.tapped or takes_hands(card, town.facts)) or lent(town, card)


def _fed(save: Save, catalogue: Catalogue, town: Town, action: FeedStore, seam: Seam) -> Change | Refusal:
    """The page sends every line it shows, each once. One that it doesn't show keeps its place (985)."""
    if len(set(action.order)) < len(action.order):
        return Refusal(Why.BAD_SHAPE)
    lines = {line.id for line in drains(desk(save, catalogue, seam), action.store) if line.movable}
    if not lines or lines != set(action.order):
        return Refusal(Why.GONE)
    sent = iter(action.order)
    return orders.StoreFed(action.store, tuple(next(sent) if name in lines else name for name in draining(town, action.store)))


def _split(save: Save, catalogue: Catalogue, action: SplitStore, seam: Seam) -> Change | Refusal:
    parts = dict(action.shares_bp)
    if len(parts) < len(action.shares_bp) or any(bp < 0 for bp in parts.values()) or sum(parts.values()) > WHOLE:
        return Refusal(Why.BAD_SHAPE)
    users = seam.users(save.economy, catalogue, facts_of(save, catalogue, seam), action.store) | set(save.economy.orders.splits.get(action.store, ()))
    if action.store not in catalogue.stores or not parts.keys() <= users:
        return Refusal(Why.GONE)
    return orders.StoreSplit(action.store, parts)
