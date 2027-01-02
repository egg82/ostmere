"""Whether a mix, a person's rules and what is queued can be set as they are asked for."""
from collections import Counter
from collections.abc import Iterable

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER, CrewId, PersonId
from ...economy import orders
from ...economy.cards import state_of
from ...economy.hands.days import waits_of
from ...economy.hands.people import crews_now, day_key
from ...economy.placing.on_crew import in_town
from ...economy.limits.asked import MOST_COUNTED, rule_fits, until_fits
from ...economy.cardlife.same_stay import takes_one_more
from ...economy.placing.party_waits import waits_for_press
from ...economy.placing.town_mixes import all_of
from ...economy.stages import mixable
from ...economy.state import CardShare, Economy, Mix, MixShare, Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ...economy.steps import Change
from ...economy.stores import Town
from ...economy.mixes.inside import inside
from ...engine.core.ids import CardId, MixId
from ..actions import Refusal, SaveMix, SetQueue, SetRules, Why
from ..handover.rule_names import can_name
from ..show.own import own_words
from ..show.picked import tap_lacks
from ..work import Queueing, queues_as

WHOLE = 10_000
MOST_QUEUED = 64
"""As many as main's queue takes (its api/limits.py, MAX_QUEUE)."""
MOST_MIXES = 256
MOST_NAME = 64
"""As long as main's (its api/limits.py, MAX_NAME)."""


def has(town: Town, mix: MixId) -> bool:
    return any(m.id == mix for m in town.economy.mixes)


def here(town: Town, who: PersonId | CrewId) -> bool:
    return who == PLAYER or who in in_town(town) or who in crews_now(town) or who in all_of(town.economy)


def room_for(economy: Economy, mix: MixId) -> bool:
    """The save has the mix, or can have one more. The game's own are made without asking."""
    return len(economy.mixes) < MOST_MIXES or any(m.id == mix for m in economy.mixes)


def name_fits(name: str | None, was: str) -> bool:
    """A name that the save has already is as long as it is: it may be sent again."""
    return name is None or len(name) <= MOST_NAME or name == was


def mix_asked(catalogue: Catalogue, town: Town, action: SaveMix) -> Change | Refusal:
    """A card that isn't open can stay in a mix that has it, but not come into one."""
    was = next((m for m in town.economy.mixes if m.id == action.mix), None)
    name = action.name if action.name is not None else was.name if was else "" if town.economy.mixes else own_words(catalogue).get("first_mix", "")
    if not room_for(town.economy, action.mix) or not name_fits(action.name, was.name if was else ""):
        return Refusal(Why.BAD_SHAPE)
    named = [part.card if isinstance(part, CardShare) else part.mix for part in action.parts]
    mixes = {m.id: m.parts for m in town.economy.mixes} | {action.mix: action.parts}
    if len(set(named)) < len(named) or any(p.share_bp <= 0 for p in action.parts) or sum(p.share_bp for p in action.parts) > WHOLE:
        return Refusal(Why.BAD_SHAPE)
    held = [p.mix for p in action.parts if isinstance(p, MixShare)]
    if any(mix not in mixes for mix in held) or action.mix in inside(mixes, held):
        return Refusal(Why.BAD_SHAPE)
    kept = {p.card for p in (was.parts if was else ()) if isinstance(p, CardShare)}
    for part in action.parts:
        if isinstance(part, CardShare) and part.card not in kept:
            card = catalogue.cards.get(part.card)
            if card is None or not mixable(state_of(town.economy, card.id), card) or not town.facts.holds(card.when):
                return Refusal(Why.GONE)
    return orders.MixSaved(Mix(action.mix, name, action.parts))


def added[Row](sent: Iterable[Row], saved: Iterable[Row]) -> tuple[Row, ...]:
    """The rows that the save doesn't have, a row sent more often than it is saved among them. Only these are checked: the page sends
    whole lists, so a saved row is never refused, whatever is on screen or whatever hour it is."""
    return tuple((Counter(sent) - Counter(saved)).elements())


def _uncounted(entry: Queued) -> Queued:
    """The job alone. A count that has gone down since the page was read is no reason to refuse a list."""
    return QueuedRun(entry.card) if isinstance(entry, QueuedRun) else QueuedTap(entry.card) if isinstance(entry, QueuedTap) else entry


def rules_asked(town: Town, action: SetRules) -> Change | Refusal:
    """What a saved rule of that day names already is never refused in a changed one, so that one that is over in two things can be mended in
    one of them at a time (1163)."""
    who = day_key(town, action.who)
    was = town.economy.days.get(who)
    saved = was.rules if was else ()
    new = added(action.rules, saved)
    if not here(town, action.who) or not all(isinstance(rule, TapRule) or has(town, rule.mix) for rule in new):
        return Refusal(Why.GONE)
    named, known = {rule.card for rule in saved if isinstance(rule, TapRule)}, {when for rule in saved for when in waits_of(rule)}
    if why := next((why for rule in new if isinstance(rule, TapRule) and rule.card not in named and (why := _unnamed(town, who, rule.card))), None):
        return Refusal(why)
    if not all(rule_fits(town, rule, known) for rule in new):
        return Refusal(Why.BAD_SHAPE)
    return orders.RulesSet(who, action.rules, action.under_next)


def queue_asked(catalogue: Catalogue, town: Town, action: SetQueue) -> Change | Refusal:
    queue = action.queue
    if len(queue) - sum(isinstance(entry, QueuedTap | QueuedRun) and (entry.before_rules or isinstance(entry, QueuedTap) and entry.answered) for entry in town.economy.orders.queue) > MOST_QUEUED:
        return Refusal(Why.QUEUE_FULL)
    for entry in added(map(_uncounted, queue), map(_uncounted, town.economy.orders.queue)):
        if isinstance(entry, QueuedTap | QueuedRun):
            if why := _shut(town, entry.card):
                return Refusal(why)
            if (queues_as(catalogue.cards[entry.card], town.facts) is Queueing.RUN) is not isinstance(entry, QueuedRun) or _shut(town, entry.card):
                return Refusal(Why.BAD_SHAPE)
        elif not isinstance(entry, QueuedMix) or not has(town, entry.mix):
            return Refusal(Why.GONE)
        elif not until_fits(town, entry.until):
            return Refusal(Why.BAD_SHAPE)
    past = {_uncounted(entry) for entry in town.economy.orders.queue if isinstance(entry, QueuedTap | QueuedRun) and entry.times > MOST_COUNTED}
    if any(isinstance(entry, QueuedTap | QueuedRun) and entry.times > MOST_COUNTED and _uncounted(entry) not in past for entry in queue):
        return Refusal(Why.BAD_SHAPE)
    if not action.tapped:
        return orders.QueueSet(queue)
    if not queue or not isinstance(queue[0], QueuedRun):
        return Refusal(Why.BAD_SHAPE)
    return tap_lacks(town, catalogue.cards[queue[0].card]) or orders.QueueSet(queue, starts=True)


def _shut(town: Town, name: CardId) -> Why | None:
    """Why the queue can't tap that card. None: it `queues_as` something, or is a trip of the player's own."""
    card = town.plan.catalogue.cards.get(name)
    if card is None:
        return Why.UNKNOWN_CARD
    return None if queues_as(card, town.facts) or waits_for_press(town, card) or takes_one_more(town, card) else Why.GONE


def _unnamed(town: Town, who: PersonId | CrewId, name: CardId) -> Why | None:
    """Why a rule on that day can't name that card. `lends` refuses another's job."""
    if name not in town.plan.catalogue.cards:
        return Why.UNKNOWN_CARD
    return None if can_name(town, who, name) else Why.GONE
