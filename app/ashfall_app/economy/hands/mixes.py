"""Which mix runs, what its shares come to, and what an action does to the saved ones."""
from collections.abc import Mapping, Set
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Atom, Fact, Facts
from ...design.evaluate import first
from ...design.ids import OPENING, PLAYER, CrewId, PersonId
from ...design.until_change.same import Same, both
from ...engine.core.ids import CardId, MixId
from ..limits.rooms import CROWDED, RULED
from ..limits.rule_lines import full, lines
from ..loads.laying import beside
from ..loads.lying import by_load
from ..needs.rules_over import over_by
from ..settling.free import free
from ..shares import NONE, WHOLE
from ..stages import under_way
from ..state import (UNSET, Day, Economy, MixRule, MixShare, NeedIs, OnStore, Otherwise, Queued, QueuedMix, QueuedRun, Rule, RuleKind, SeasonIs, TapRule)
from ..stores import Town
from ..mixes.inside import parts_in
from .days import only, waits_of
from .line_runs import can_begin, waits_to_fill

type Shares = Mapping[CardId, Fraction]
"""Parts of one's time. What they leave of the whole is idle."""
_SAVED = Same[dict[MixId | None, Shares]](6, both)
_RETIRED = Same[dict[MixId, tuple[CardId, ...]]](6, both)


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


def runs(town: Town, who: PersonId | CrewId, able: Set[CardId] | None = None) -> Runs:
    """`able`: what somebody whose day it is can do, whom a rule on any other job passes by. None: whoever it is. The player's go by `can_begin`, and
    anybody else's passes on while a store that its job takes waits to fill, or the job has no room. For a rule on a mix see `_can_run`."""
    day = town.economy.days.get(who, UNSET)
    passed = list[int]()
    if (tap := in_hand(town, day)) is not None:
        return Runs(None, (), tap)
    for n, rule in enumerate(day.rules):
        if isinstance(rule, TapRule):
            if (card := line_of(town, day, n)) is not None:
                can = town.facts.holds(card.when) and not retired(town, rule.card)
                if can and (can_begin(town, rule.card) if who == PLAYER else (able is None or rule.card in able) and not waits_to_fill(town, card) and CROWDED + rule.card not in town.economy.tallies):
                    return Runs(None, tuple(passed), rule.card, n)
                passed.append(n)
        elif rule_holds(town, day, n):
            if _can_run(town, rule.mix, None if who == PLAYER else able):
                if isinstance(rule.when, Otherwise) and who == PLAYER and queued_mix(town):
                    break
                return Runs(rule.mix, tuple(passed), by=n)
            passed.append(n)
    head = queued_mix(town) if who == PLAYER else None
    return Runs(head.mix if head else day.active, tuple(passed))


def line_of(town: Town, day: Day, n: int) -> Card | None:
    """The standing job that the rule at that position asks for, while it holds."""
    rule = day.rules[n]
    card = town.plan.catalogue.cards[rule.card] if isinstance(rule, TapRule) else None
    return card if card and card.standing and not by_load(card) and rule_holds(town, day, n) else None


def in_hand(town: Town, day: Day) -> CardId | None:
    """The tapped card, while it can be worked. One that has the whole day stays in hand, though it couldn't begin now."""
    tap = day.tap
    held = tap is not None and (state := town.economy.cards.get(tap)) is not None and state.whole_day
    return tap if tap is not None and (held or town.facts.holds(town.plan.catalogue.cards[tap].when)) else None


def before_next(town: Town, day: Day) -> Day:
    """The day as Next sees it: an entry goes after every rule with a condition and before an Otherwise rule (679)."""
    end = next((n for n, rule in enumerate(day.rules)
                if isinstance(rule, MixRule) and isinstance(rule.when, Otherwise) and _can_run(town, rule.mix)), len(day.rules))
    return only(day, range(end))


def controlling(town: Town) -> Queued | None:
    """The entry of the queue whose card is tapped or line run next, or whose mix runs: the first that can start. No rate is asked, since
    the rates come of it. What wants no hands is none of these: it starts beside whatever else goes on."""
    return next((entry for entry in town.economy.orders.queue if not beside(town, entry) and not town.cant_start(town, entry)), None)


def queued_mix(town: Town) -> QueuedMix | None:
    """The queue's own mix, while no entry before it can start."""
    head = controlling(town)
    return head if isinstance(head, QueuedMix) else None


def rule_holds(town: Town, day: Day, n: int) -> bool:
    """Whether the rule at that position of the day holds now, whatever it runs and whether or not that can run. One that is over never does."""
    return not any(waiting(town, day, n)) and over_by(town, day.rules[n]) is None


def waiting(town: Town, day: Day, n: int) -> tuple[bool, ...]:
    """Of each thing that the rule at that position waits on, whether it doesn't hold now."""
    return tuple(not _holds(when, on, town.facts) for when, on in zip(waits_of(day.rules[n]), (n in day.on, n in day.and_on)))


def _holds(when: RuleKind, on: bool, facts: Facts) -> bool:
    match when:
        case OnStore():
            return on
        case SeasonIs(season):
            return facts.value((Fact.STATE, "season")) == season
        case NeedIs(state):
            return facts.holds(Atom(Fact.STATE, state))
        case Otherwise():
            return True


def retired_in(town: Town, mix: MixId) -> tuple[CardId, ...]:
    """The cards in it whose place another took by what the player did: the mix stops, and runs again once it is saved without them (SC43).
    One that only waits, or whose store ran out, or that is finished, stops nothing."""
    known = _RETIRED.of((town.economy.mixes, town.facts.stands), dict[MixId, tuple[CardId, ...]])
    if mix not in known:
        known[mix] = tuple(card for card in saved_shares(town, mix) if stops(town, card))
    return known[mix]


def stops(town: Town, card: CardId) -> bool:
    return retired(town, card) and not ran_out(town, card) and share_to(town, card) is not None


def ran_out(town: Town, card: CardId) -> bool:
    """It has used up what it lived on, and is gone for good."""
    work = town.plan.catalogue.cards[card].standing
    return work is not None and work.out_of is not None and retired(town, card)


def _can_run(town: Town, mix: MixId, able: Set[CardId] | None = None) -> bool:
    """A rule's mix runs: it hasn't stopped, and one of its jobs can go on now, for who is `able` to do that (1158). One that has
    been emptied runs too, and the day is idle under it (802)."""
    from .heads import stuck  # deferred: heads -> here
    return not retired_in(town, mix) and not stuck(town, mix, able)


def retired(town: Town, card: CardId) -> bool:
    if card in town.plan.catalogue.heirs:
        return town.facts.holds(town.plan.catalogue.heirs[card][0])
    work = town.plan.catalogue.cards[card].standing
    return work is not None and work.retired_by is not None and town.facts.holds(work.retired_by)


def share_to(town: Town, card: CardId) -> CardId | None:
    """The card that takes the place of one that is retired, None where none does."""
    if card in town.plan.catalogue.heirs:
        return town.plan.catalogue.heirs[card][1]
    work = town.plan.catalogue.cards[card].standing
    return first(work.share_to, town.facts.holds) if work else None


def took_place(town: Town, card: CardId) -> tuple[CardId, ...]:
    """Those that took its place, one after another: the last of them has it now. Empty where none did."""
    out = (card,)
    while retired(town, out[-1]) and (new := share_to(town, out[-1])) and new not in out:
        out = (*out, new)
    return out[1:]


def places_taken(town: Town) -> Mapping[CardId, tuple[CardId, ...]]:
    """Of each card that took another's place: all whose place it has, through others too (SC24)."""
    out = dict[CardId, tuple[CardId, ...]]()
    for old in town.plan.catalogue.can_give_way:
        out |= {at: (*out.get(at, ()), old) for at in took_place(town, old)}
    return out


def shares_of(town: Town, mix: MixId | None) -> Shares:
    """Each card's in a mix that can run, and nothing in one that has stopped."""
    return {} if mix is not None and retired_in(town, mix) else saved_shares(town, mix)


def saved_shares(town: Town, mix: MixId | None) -> Shares:
    """Each card's, with those of the mixes inside it scaled by their own. A mix inside itself adds nothing.
    One instant asks it hundreds of times of the same mixes, whatever moves in the stores."""
    known = _SAVED.of((town.economy.mixes, town.facts.stands), dict[MixId | None, Shares])
    if mix not in known:
        known[mix] = _saved(town, mix)
    return known[mix]


def _saved(town: Town, mix: MixId | None) -> Shares:
    out: dict[CardId, Fraction] = {}
    for card, share in parts_in(town.economy.mixes, mix).items() if mix is not None else ():
        at = goes_by(town, card)
        out[at] = out.get(at, NONE) + share
    return out


def goes_by(town: Town, card: CardId) -> CardId:
    """The card that a part of a mix is now: another only where the story gave its place away."""
    return share_to(town, card) or card if card in town.plan.catalogue.told_over and retired(town, card) else card


def shares_now(town: Town, who: PersonId | CrewId, able: Set[CardId] | None = None) -> Shares:
    """What they do with their time by their own tap, rules and mix."""
    now = runs(town, who, able)
    return {now.card: WHOLE} if now.card is not None else shares_of(town, now.mix)


def has_share(town: Town, who: PersonId | CrewId, card: CardId) -> bool:
    return shares_now(town, who).get(card, NONE) > 0


def share_set(town: Town, card: CardId) -> Fraction:
    """Its share of the mix that the player's day runs, or goes back to when a tap or a rule's job lets go of their hands."""
    mix = runs(town, PLAYER).mix or town.economy.days.get(PLAYER, Day(None)).active
    return shares_of(town, mix).get(card, NONE)


def idle_by_choice(town: Town, who: PersonId, crew: CrewId | None, able: Set[CardId] | None = None) -> bool:
    """The mix that is on their day has nothing in it (789), or they have no share of their own and their crew's has: idle time,
    which no other job takes."""
    def emptied(whose: PersonId | CrewId) -> bool:
        mix = runs(town, whose, able).mix
        return mix is not None and not saved_shares(town, mix)

    return emptied(who) or crew is not None and not shares_now(town, who, able) and emptied(crew)


def set_by_player(town: Town, whose: PersonId | CrewId, able: Set[CardId] | None = None) -> bool:
    """The mix that is on for them is one that the player set (EN81): their rule's, or the day's own unless the story gave it. It does only
    what is in it. So does a rule's job on anybody's day but the player's."""
    now, day = runs(town, whose, able), town.economy.days.get(whose, UNSET)
    return now.mix is not None and not (day.given and now.by is None) or now.card is not None and whose != PLAYER


def keeps_to_mix(town: Town, who: PersonId, crew: CrewId | None, able: Set[CardId] | None = None) -> bool:
    """The mix on their day, or on their crew's, is the player's: nothing outside it takes their time."""
    return any(whose and set_by_player(town, whose, able) for whose in (who, crew))


def order_now(town: Town) -> tuple[Card, ...]:
    """Which card pays first where two want one store: the one higher in the player's running mix (ruling 336). Those that aren't in it
    come after, in the order of the story."""
    place = {card: n for n, card in enumerate(shares_now(town, PLAYER))}
    first = sorted((card for card in town.plan.jobs if card.id in place), key=lambda card: place[card.id])
    return (*first, *(card for card in town.plan.jobs if card.id not in place))


def latched(town: Town) -> Mapping[PersonId | CrewId, Day]:
    """Each day with the rules on that a store's level has set off and not yet let go, and with the tap whose bar is
    still filling, or whose line a rule or an entry of the queue still runs."""
    economy = town.economy
    runs_out = {entry.card for entry in economy.orders.queue if isinstance(entry, QueuedRun)}
    return {who: replace(day, tap=day.tap if day.tap is not None and (day.tap in runs_out or day.tap in day.bars or day.tap in economy.cards and under_way(economy.cards[day.tap])) else None,
                         on=tuple(n for n, rule in enumerate(day.rules) if _on(town, rule, rule.when, n in day.on)),
                         and_on=tuple(n for n, rule in enumerate(day.rules) if _on(town, rule, rule.and_when, n in day.and_on)))
            for who, day in economy.days.items()}


def ruled(town: Town) -> dict[str, int]:
    """The tally of the line that a rule has the player's hands on, if one does: 1 once they have put something in, and 0 until then. The
    opening's are tapped, and `Day.tap` has them."""
    if not any(isinstance(rule, TapRule) for rule in town.economy.days.get(PLAYER, UNSET).rules):
        return {}
    now = runs(town, PLAYER)
    late = now.by is not None and now.card is not None and town.plan.catalogue.cards[now.card].stretch != OPENING
    return {(name := f"{RULED}{now.card}"): town.economy.tallies.get(name, 0)} if late else {}


def _on(town: Town, rule: Rule, when: RuleKind | None, was: bool) -> bool:
    if not isinstance(when, OnStore):
        return False
    if not when.over and full(town, when.store):
        return False
    there, line = free(town, when.store), lines(town, rule, when)[was]
    return (there > line if when.over else there < line) and over_by(town, rule) is None


def in_use(economy: Economy) -> set[MixId | None]:
    """What a day has as its mix, a rule runs or Next holds."""
    return ({day.active for day in economy.days.values()} | {entry.mix for entry in economy.orders.queue if isinstance(entry, QueuedMix)}
            | {rule.mix for day in economy.days.values() for rule in day.rules if isinstance(rule, MixRule)})


def spare(economy: Economy, mix: MixId) -> bool:
    """It has nothing in it, and no day, rule, entry of Next or other mix names it: the game may delete it (803). One with a job never is."""
    named = in_use(economy) | {part.mix for m in economy.mixes for part in m.parts if isinstance(part, MixShare)}
    return mix not in named and any(m.id == mix and not m.parts for m in economy.mixes)


def delete_mix(economy: Economy, mix: MixId) -> Economy:
    """The rules that run it and its entries in the queue go with it, and it leaves every mix that holds it, whose share of it is then idle."""
    mixes = tuple(replace(m, parts=tuple(p for p in m.parts if not (isinstance(p, MixShare) and p.mix == mix)))
                  for m in economy.mixes if m.id != mix)
    queue = tuple(entry for entry in economy.orders.queue if not (isinstance(entry, QueuedMix) and entry.mix == mix))
    return replace(economy, mixes=mixes, orders=replace(economy.orders, queue=queue), days={who: after for who, day in economy.days.items()
                                                                            if (after := _without(day, mix)) != Day(None) or day.own is None})


def _without(day: Day, mix: MixId) -> Day:
    kept = [i for i, rule in enumerate(day.rules) if isinstance(rule, TapRule) or rule.mix != mix]
    return replace(only(day, kept), active=None if day.active == mix else day.active, own=None if day.own == mix else day.own)
