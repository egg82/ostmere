"""Which mix runs, what its shares come to, and what an action does to the saved ones."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Fact, Facts
from ...design.effects import CardTarget, Effect
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, PersonId
from ...engine.core.ids import CardId, MixId, StoreId
from ..shares import NONE, WHOLE
from ..state import CardShare, Day, Economy, MixRule, MixShare, Otherwise, RuleKind, SeasonIs, StoreLevel
from ..stores import Town, amount_in

type Shares = Mapping[CardId, Fraction]
"""Parts of one's time. What they leave of the whole is idle."""


@dataclass(frozen=True)
class Runs:
    mix: MixId | None
    """What runs now: a rule's mix, or else the player's choice."""
    passed: tuple[int, ...]
    """The positions of the rules that hold and are passed over, because their mix can't run."""


def runs(town: Town, who: PersonId | CrewId) -> Runs:
    day = town.economy.days.get(who, Day(None))
    passed = list[int]()
    for n, rule in enumerate(day.rules):
        if _holds(rule.when, n in day.on, town.facts):
            if not retired_in(town, rule.mix):
                return Runs(rule.mix, tuple(passed))
            passed.append(n)
    return Runs(day.active, tuple(passed))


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
    work = town.plan.catalogue.cards[card].standing
    return work is not None and work.retired_by is not None and town.facts.holds(work.retired_by)


def share_to(town: Town, card: CardId) -> CardId | None:
    """The card that has the share of one that is retired, None where the share stands idle."""
    work = town.plan.catalogue.cards[card].standing
    return first(work.share_to, town.facts.holds) if work else None


def shares_of(town: Town, mix: MixId | None) -> Shares:
    """Each card's, with those of the mixes inside it scaled by their own. A mix inside itself adds nothing."""
    out: dict[CardId, Fraction] = {}
    for card, share in _parts({m.id: m.parts for m in town.economy.mixes}, mix, WHOLE, ()):
        at = share_to(town, card) or card if retired(town, card) else card
        out[at] = out.get(at, NONE) + share
    return out


def _parts(mixes: Mapping[MixId, tuple[CardShare | MixShare, ...]], mix: MixId | None, of: Fraction,
           inside: tuple[MixId, ...]) -> list[tuple[CardId, Fraction]]:
    if mix is None or mix in inside:
        return []
    out = list[tuple[CardId, Fraction]]()
    for part in mixes.get(mix, ()):
        share = of * Fraction(part.share_bp, 10_000)
        out += [(part.card, share)] if isinstance(part, CardShare) else _parts(mixes, part.mix, share, (*inside, mix))
    return out


def has_share(town: Town, who: PersonId | CrewId, card: CardId) -> bool:
    return shares_of(town, runs(town, who).mix).get(card, NONE) > 0


def order_now(town: Town) -> tuple[Card, ...]:
    """Which card pays first where two want one store: the one higher in the player's running mix (ruling 336). Those that aren't in it
    come after, in the order of the story."""
    place = {card: n for n, card in enumerate(shares_of(town, runs(town, PLAYER).mix))}
    return tuple(sorted(town.plan.jobs, key=lambda card: place.get(card.id, len(place))))


def latched(economy: Economy) -> Mapping[PersonId | CrewId, Day]:
    """Each day with the rules on that a store's level has set off and not yet let go."""
    return {who: replace(day, on=tuple(n for n, rule in enumerate(day.rules) if _on(economy, rule, n in day.on)))
            for who, day in economy.days.items()}


def _on(economy: Economy, rule: MixRule, was: bool) -> bool:
    when = rule.when
    if not isinstance(when, StoreLevel):
        return False
    there, line = amount_in(economy, when.store), when.until if was else when.level
    return there > line if when.over else there < line


def marks(economy: Economy) -> list[tuple[StoreId, int]]:
    """What a store crosses as a rule comes on or lets go, as measures.Turn."""
    levels = [rule.when for day in economy.days.values() for rule in day.rules if isinstance(rule.when, StoreLevel)]
    return [(when.store, line + when.over) for when in levels for line in (when.level, when.until)]


def start_with(town: Town, effect: Effect) -> Economy:
    """Puts what a card starts with into the player's own mix. Idle time goes first, and then the last of the mix. Rates on one card are
    one setting: each acts as it comes to hold, and lets the others act again. With no mix yet it waits for one."""
    economy, target, mine = town.economy, effect.within[0], town.economy.days.get(PLAYER, Day(None)).active
    if not isinstance(target, CardTarget) or not isinstance(effect.amount, Fraction) or mine not in {m.id for m in economy.mixes}:
        return economy
    share = CardShare(target.card, int(effect.amount * 100))
    mixes = tuple(replace(m, parts=_with_share(m.parts, share)) if m.id == mine else m for m in economy.mixes)
    others = {e.id for e in town.plan.first_shares if e.within == effect.within}
    return replace(economy, mixes=mixes, spent={**{e: n for e, n in economy.spent.items() if e not in others}, effect.id: 1})


def _with_share(parts: tuple[CardShare | MixShare, ...], share: CardShare) -> tuple[CardShare | MixShare, ...]:
    held = [i for i, p in enumerate(parts) if isinstance(p, CardShare) and p.card == share.card]
    out = [share if i in held[:1] else p for i, p in enumerate(parts) if i not in held[1:]] + ([] if held else [share])
    over = sum(p.share_bp for p in out) - 10_000
    for i in reversed(range(len(out))):
        if over > 0 and out[i] is not share:
            less = min(over, out[i].share_bp)
            out[i], over = replace(out[i], share_bp=out[i].share_bp - less), over - less
    return tuple(p for p in out if p.share_bp)


def delete_mix(economy: Economy, mix: MixId) -> Economy:
    """The rules that run it go with it, and it leaves every mix that holds it, whose share of it is then idle."""
    mixes = tuple(replace(m, parts=tuple(p for p in m.parts if not (isinstance(p, MixShare) and p.mix == mix)))
                  for m in economy.mixes if m.id != mix)
    return replace(economy, mixes=mixes, days={who: _without(day, mix) for who, day in economy.days.items()})


def _without(day: Day, mix: MixId) -> Day:
    kept = [i for i, rule in enumerate(day.rules) if rule.mix != mix]
    return Day(None if day.active == mix else day.active, tuple(day.rules[i] for i in kept),
               tuple(new for new, old in enumerate(kept) if old in day.on))
