"""Whether a mix, a person's rules and what is queued can be set as they are asked for."""
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER, CrewId, PersonId
from ...economy import orders
from ...economy.cards import state_of
from ...economy.hands.mixes import shares_of
from ...economy.hands.people import crews_now, day_key, in_town
from ...economy.limits.asked import rule_fits, until_fits
from ...economy.stages import mixable
from ...economy.state import CardShare, Mix, MixShare, Queued, QueuedRun, QueuedTap, TapRule
from ...economy.steps import Change
from ...economy.stores import Town
from ...engine.core.ids import CardId, MixId
from ..actions import Refusal, SaveMix, SetQueue, SetRules, Why
from ..show.own import own_words
from ..show.picked import lacks
from ..work import Queueing, in_next, queues_as

WHOLE = 10_000
MOST_QUEUED = 64
"""As many as main's queue takes (its api/limits.py, MAX_QUEUE)."""


def has(town: Town, mix: MixId) -> bool:
    return any(m.id == mix for m in town.economy.mixes)


def here(town: Town, who: PersonId | CrewId) -> bool:
    return who == PLAYER or who in in_town(town) or who in crews_now(town)


def mix_asked(catalogue: Catalogue, town: Town, action: SaveMix) -> Change | Refusal:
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


def added[Row](sent: Iterable[Row], saved: Iterable[Row]) -> tuple[Row, ...]:
    """The rows that the save doesn't have, a row sent more often than it is saved among them. Only these are checked: the page sends
    whole lists, so a saved row is never refused, whatever is on screen or whatever hour it is."""
    return tuple((Counter(sent) - Counter(saved)).elements())


def _uncounted(entry: Queued) -> Queued:
    """A run's `done` is the game's count and no part of what the player asked for."""
    return replace(entry, done=0, of=0) if isinstance(entry, QueuedRun) else entry


def rules_asked(town: Town, action: SetRules) -> Change | Refusal:
    who = day_key(town, action.who)
    was = town.economy.days.get(who)
    new = added(action.rules, was.rules if was else ())
    if not here(town, action.who) or not all(isinstance(rule, TapRule) or has(town, rule.mix) for rule in new):
        return Refusal(Why.GONE)
    if why := next((why for rule in new if isinstance(rule, TapRule) and (why := _shut(town, rule.card, action.who))), None):
        return Refusal(why)
    if not all(rule_fits(town, rule) for rule in new):
        return Refusal(Why.BAD_SHAPE)
    return orders.RulesSet(who, action.rules)


def queue_asked(catalogue: Catalogue, town: Town, action: SetQueue) -> Change | Refusal:
    queue = action.queue
    if len(queue) > MOST_QUEUED:
        return Refusal(Why.QUEUE_FULL)
    for entry in added(map(_uncounted, queue), map(_uncounted, town.economy.orders.queue)):
        if isinstance(entry, QueuedTap | QueuedRun):
            if why := _shut(town, entry.card, PLAYER, action.tapped and entry == _uncounted(queue[0])):
                return Refusal(why)
            if queues_as(catalogue.cards[entry.card], town.facts) is not (Queueing.RUN if isinstance(entry, QueuedRun) else Queueing.TAP):
                return Refusal(Why.BAD_SHAPE)
        elif not has(town, entry.mix):
            return Refusal(Why.GONE)
        elif any(not in_next(catalogue.cards[card]) for card in shares_of(town, entry.mix)):
            return Refusal(Why.NOT_OPENING)
        elif not until_fits(town, entry.until):
            return Refusal(Why.BAD_SHAPE)
    if not action.tapped:
        return orders.QueueSet(queue)
    if not queue or not isinstance(queue[0], QueuedRun):
        return Refusal(Why.BAD_SHAPE)
    return lacks(town, catalogue.cards[queue[0].card]) or orders.QueueSet(queue, starts=True)


def _shut(town: Town, name: CardId, who: PersonId | CrewId, now: bool = False) -> Why | None:
    """Why the queue or a rule can't tap that card, or the player `now`. None: it `queues_as` something, for the player."""
    card = town.plan.catalogue.cards.get(name)
    if card is None:
        return Why.UNKNOWN_CARD
    if not in_next(card) and not (now and queues_as(card, town.facts)):
        return Why.NOT_OPENING
    return None if who == PLAYER and queues_as(card, town.facts) else Why.GONE
