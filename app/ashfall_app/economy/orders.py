"""What the player tells people and stores to do, one change at a time. `game` has checked that each can be done."""
from collections.abc import Mapping
from dataclasses import dataclass, replace

from ..design.ids import PLAYER, BillId, ConsumerId, CrewId, EffectId, PersonId
from ..engine.core.ids import CardId, MixId, StoreId
from .changes import unlaid
from .hands.cut_in import queued
from .hands.mixes import delete_mix
from .hands.people import one_named
from .nights.counted import sized
from .placing import town_mixes
from .state import Day, Economy, Mix, Otherwise, PartyRule, Queued, Rule, TapRule
from .stores import Town


@dataclass(frozen=True)
class MixSaved:
    """A new one, or another form of the one with its id, which keeps its place."""

    mix: Mix


@dataclass(frozen=True)
class MixDeleted:
    mix: MixId


@dataclass(frozen=True)
class MixRun:
    who: PersonId | CrewId
    mix: MixId | None


@dataclass(frozen=True)
class RulesSet:
    who: PersonId | CrewId
    rules: tuple[Rule, ...]
    under: int | None = None
    """How many of the player's rules are under Next. None: those that were, and are there still."""


@dataclass(frozen=True)
class Placed:
    people: tuple[PersonId, ...]
    to: CrewId | None
    """A crew or a town mix. None: a new town mix."""


@dataclass(frozen=True)
class TownMixNamed:
    mix: CrewId | None
    """None: a new one."""
    name: str


@dataclass(frozen=True)
class TownMixDeleted:
    mix: CrewId


@dataclass(frozen=True)
class StoreSplit:
    store: StoreId
    parts: Mapping[ConsumerId, int]
    """Basis points. With none the store goes in equal parts again."""


@dataclass(frozen=True)
class StoreFed:
    store: StoreId
    order: tuple[EffectId, ...]
    """The first fed first."""


@dataclass(frozen=True)
class BillOrdered:
    lines: tuple[BillId, ...]
    """Every line there is, whatever its season."""


@dataclass(frozen=True)
class QueueSet:
    queue: tuple[Queued, ...]
    starts: bool = False
    """The first is a line that the player starts now."""


@dataclass(frozen=True)
class TakenBack:
    """The player no longer asks for a job of which nothing has begun, or for the party that waits to go on it. All that was set aside for it goes back into the stores."""

    card: CardId


@dataclass(frozen=True)
class PartyRuled:
    rule: PartyRule


@dataclass(frozen=True)
class CartsSized:
    """Which carts run on the line, as its page sets them. The big ones run until it says otherwise."""

    small: bool


type Order = PartyRuled | MixSaved | MixDeleted | MixRun | RulesSet | Placed | TownMixNamed | TownMixDeleted | StoreSplit | StoreFed | BillOrdered | QueueSet | TakenBack | CartsSized


def _under(day: Day, rules: tuple[Rule, ...], under: int | None) -> tuple[int, ...]:
    """Otherwise stays last, so they are counted from it. As many rules as before are the same ones, one of them changed or two in each other's
    place; a list grown by a page without the row has its new rule last, so all from the first one that was under Next down stay there."""
    end = next((n for n, rule in enumerate(rules) if isinstance(rule.when, Otherwise)), len(rules))
    if under is None and len(rules) == len(day.rules):
        under = len(day.under)
    if under is not None:
        return tuple(range(max(0, end - under), end))
    were = [day.rules[n] for n in day.under]
    return tuple(range(next((n for n, rule in enumerate(rules[:end]) if rule in were), end), end))


def ordered(town: Town, order: Order) -> Economy:
    economy = town.economy
    match order:
        case MixSaved(mix):
            had = any(m.id == mix.id for m in economy.mixes)
            days = {who: replace(day, given=day.given and day.active != mix.id) for who, day in economy.days.items()}
            return replace(economy, days=days, mixes=tuple(mix if m.id == mix.id else m for m in economy.mixes) if had else (*economy.mixes, mix))
        case MixDeleted(mix):
            return delete_mix(economy, mix)
        case MixRun(who, mix):
            day = replace(economy.days.get(who, Day(None)), active=mix, given=False, own=None if mix else economy.days.get(who, Day(None)).own)
            # a day with nothing left in it has no row, as before anything was set
            days = {**economy.days, who: day} if day != Day(None) else {w: d for w, d in economy.days.items() if w != who}
            return replace(economy, days=days, placed=town_mixes.back_on(economy, who, one_named(town)) if mix else economy.placed)
        case RulesSet(who, rules, under):
            day = economy.days.get(who, Day(None))
            held, and_held = [replace(day.rules[n], and_when=None) for n in day.on], [_second(day.rules[n]) for n in day.and_on]
            on = tuple(n for n, rule in enumerate(rules) if replace(rule, and_when=None) in held)
            and_on = tuple(n for n, rule in enumerate(rules) if _second(rule) in and_held)
            given = [rule for n, rule in enumerate(day.rules) if n not in day.made]
            made = tuple(n for n, rule in enumerate(rules) if rule not in given)
            return replace(economy, days={**economy.days, who: replace(day, rules=rules, on=on, and_on=and_on, made=made, under=_under(day, rules, under) if who == PLAYER else ())})
        case Placed(people, to):
            return town_mixes.placed(economy, people, to, one_named(town))
        case TownMixNamed(mix, name):
            return town_mixes.named(economy, mix, name)
        case TownMixDeleted(mix):
            return town_mixes.deleted(economy, mix)
        case QueueSet(queue, starts):
            return queued(town, queue, starts)
        case TakenBack(card):
            economy = unlaid(town, card)
            return replace(economy, cards={**economy.cards, card: replace(economy.cards[card], tapped=False, next_party=())})
        case PartyRuled(rule):
            return replace(economy, orders=replace(economy.orders, party=rule))
        case BillOrdered(lines):
            return replace(economy, orders=replace(economy.orders, bill=lines))
        case CartsSized(small):
            return sized(economy, small)
        case StoreFed(store, rates):
            return replace(economy, orders=replace(economy.orders, fed={**economy.orders.fed, store: rates}))
        case StoreSplit(store, parts):
            splits = {s: p for s, p in economy.orders.splits.items() if s != store}
            return replace(economy, orders=replace(economy.orders, splits={**splits, store: parts} if parts else splits))


def _second(rule: Rule) -> tuple[object, ...]:
    """The second thing it waits on, and what it runs. Each of the two stays latched as the player sets the other."""
    return rule.and_when, rule.card if isinstance(rule, TapRule) else rule.mix, type(rule)
