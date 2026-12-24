"""Which mix runs, what its shares come to, and what an action does to the saved ones."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Fact, Facts
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, PersonId
from ...engine.core.ids import CardId, MixId, StoreId
from ..shares import NONE, WHOLE
from ..stages import under_way
from ..state import CardShare, Day, Economy, MixShare, Otherwise, QueuedMix, QueuedRun, Rule, RuleKind, SeasonIs, StoreLevel, TapRule
from ..stores import Town, amount_in
from .line_runs import can_begin

type Shares = Mapping[CardId, Fraction]
"""Parts of one's time. What they leave of the whole is idle."""


@dataclass(frozen=True)
class Runs:
    mix: MixId | None
    """What runs now: a rule's mix, or else the player's choice."""
    passed: tuple[int, ...]
    """The positions of the rules that hold and are passed over, because their mix or their line can't run."""
    card: CardId | None = None
    """The one card that has all of the hands in place of a mix: one that was tapped, or a line that a rule asks for."""
    by: int | None = None
    """The position of the rule that sets this, None where none does."""


def runs(town: Town, who: PersonId | CrewId) -> Runs:
    day = town.economy.days.get(who, Day(None))
    passed = list[int]()
    if day.tap is not None and town.facts.holds(town.plan.catalogue.cards[day.tap].when):
        return Runs(None, (), day.tap)
    for n, rule in enumerate(day.rules):
        if isinstance(rule, TapRule):
            if n in day.on and town.plan.catalogue.cards[rule.card].standing:
                if town.facts.holds(town.plan.catalogue.cards[rule.card].when) and not retired(town, rule.card) and can_begin(town, rule.card):
                    return Runs(None, tuple(passed), rule.card, n)
                passed.append(n)
        elif _holds(rule.when, n in day.on, town.facts):
            if not retired_in(town, rule.mix):
                return Runs(rule.mix, tuple(passed), by=n)
            passed.append(n)
    head = queued_mix(town.economy) if who == PLAYER else None
    return Runs(head.mix if head else day.active, tuple(passed))


def queued_mix(economy: Economy) -> QueuedMix | None:
    """The queue's own mix, which controls from the front alone. No rate is asked (heads.controlling), since the rates come of it."""
    head = next(iter(economy.orders.queue), None)
    return head if isinstance(head, QueuedMix) else None


def _holds(when: RuleKind, on: bool, facts: Facts) -> bool:
    match when:
        case StoreLevel():
            return on
        case SeasonIs(season):
            return facts.value((Fact.STATE, "season")) == season
        case Otherwise():
            return True


def retired_in(town: Town, mix: MixId) -> tuple[CardId, ...]:
    """The cards in it that are gone for good, and nothing stands in for. They are all that keeps a rule's mix from running: one that only
    waits for its store still runs."""
    return tuple(card for card in shares_of(town, mix) if retired(town, card))


def retired(town: Town, card: CardId) -> bool:
    if card in town.plan.catalogue.heirs:
        return town.facts.holds(town.plan.catalogue.heirs[card][0])
    work = town.plan.catalogue.cards[card].standing
    return work is not None and work.retired_by is not None and town.facts.holds(work.retired_by)


def share_to(town: Town, card: CardId) -> CardId | None:
    """The card that has the share of one that is retired, None where the share stands idle."""
    if card in town.plan.catalogue.heirs:
        return town.plan.catalogue.heirs[card][1]
    work = town.plan.catalogue.cards[card].standing
    return first(work.share_to, town.facts.holds) if work else None


def shares_of(town: Town, mix: MixId | None) -> Shares:
    """Each card's, with those of the mixes inside it scaled by their own. A mix inside itself adds nothing."""
    out: dict[CardId, Fraction] = {}
    for card, share in parts_in({m.id: m.parts for m in town.economy.mixes}, mix, WHOLE, ()):
        at = share_to(town, card) or card if retired(town, card) else card
        out[at] = out.get(at, NONE) + share
    return out


def shares_now(town: Town, who: PersonId | CrewId) -> Shares:
    """What they do with their time by their own tap, rules and mix."""
    now = runs(town, who)
    return {now.card: WHOLE} if now.card is not None else shares_of(town, now.mix)


def parts_in(mixes: Mapping[MixId, tuple[CardShare | MixShare, ...]], mix: MixId | None, of: Fraction,
             inside: tuple[MixId, ...]) -> list[tuple[CardId, Fraction]]:
    if mix is None or mix in inside:
        return []
    out = list[tuple[CardId, Fraction]]()
    for part in mixes.get(mix, ()):
        share = of * Fraction(part.share_bp, 10_000)
        out += [(part.card, share)] if isinstance(part, CardShare) else parts_in(mixes, part.mix, share, (*inside, mix))
    return out


def has_share(town: Town, who: PersonId | CrewId, card: CardId) -> bool:
    return shares_now(town, who).get(card, NONE) > 0


def order_now(town: Town) -> tuple[Card, ...]:
    """Which card pays first where two want one store: the one higher in the player's running mix (ruling 336). Those that aren't in it
    come after, in the order of the story."""
    place = {card: n for n, card in enumerate(shares_now(town, PLAYER))}
    return tuple(sorted(town.plan.jobs, key=lambda card: place.get(card.id, len(place))))


def latched(economy: Economy) -> Mapping[PersonId | CrewId, Day]:
    """Each day with the rules on that a store's level has set off and not yet let go, and with the tap whose bar is
    still filling, or whose line a rule or an entry of the queue still runs."""
    lines = {entry.card for entry in economy.orders.queue if isinstance(entry, QueuedRun)}
    return {who: replace(day, tap=day.tap if day.tap is not None and (day.tap in lines or day.tap in day.bars or day.tap in economy.cards and under_way(economy.cards[day.tap])) else None,
                         on=tuple(n for n, rule in enumerate(day.rules) if _on(economy, rule, n in day.on)))
            for who, day in economy.days.items()}


def _on(economy: Economy, rule: Rule, was: bool) -> bool:
    when = rule.when
    if not isinstance(when, StoreLevel):
        return False
    there, line = amount_in(economy, when.store), when.until if was else _comes_on(rule, when)
    return there > line if when.over else there < line


def _comes_on(rule: Rule, when: StoreLevel) -> int:
    """The line a store has to be past. A rule that taps comes on at its level, and one with a mix past it."""
    return when.level + (-1 if when.over else 1) * isinstance(rule, TapRule)


def levels(economy: Economy) -> list[tuple[StoreId, int]]:
    """What a store crosses as a rule comes on or lets go, as measures.Turn."""
    whens = [(rule, rule.when) for day in economy.days.values() for rule in day.rules if isinstance(rule.when, StoreLevel)]
    return [(when.store, line + when.over) for rule, when in whens for line in (_comes_on(rule, when), when.until)]


def delete_mix(economy: Economy, mix: MixId) -> Economy:
    """The rules that run it and its entries in the queue go with it, and it leaves every mix that holds it, whose share of it is then idle."""
    mixes = tuple(replace(m, parts=tuple(p for p in m.parts if not (isinstance(p, MixShare) and p.mix == mix)))
                  for m in economy.mixes if m.id != mix)
    queue = tuple(entry for entry in economy.orders.queue if not (isinstance(entry, QueuedMix) and entry.mix == mix))
    return replace(economy, mixes=mixes, orders=replace(economy.orders, queue=queue), days={who: _without(day, mix) for who, day in economy.days.items()})


def _without(day: Day, mix: MixId) -> Day:
    kept = [i for i, rule in enumerate(day.rules) if isinstance(rule, TapRule) or rule.mix != mix]
    return replace(day, active=None if day.active == mix else day.active, rules=tuple(day.rules[i] for i in kept),
                   on=tuple(new for new, old in enumerate(kept) if old in day.on), made=tuple(new for new, old in enumerate(kept) if old in day.made))
