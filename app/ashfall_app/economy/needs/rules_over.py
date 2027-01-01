"""Which of the rules can never run again, because what they wait on or what they run is gone (SC75). They keep their place in the day, and
neither hold nor count. Worked out each time, and never saved."""
from enum import Enum

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..hands.days import waits_of
from ..stages import finished
from ..state import CardState, Day, NeedIs, OnStore, Rule, RuleKind, TapRule
from ..stores import Town
from .cures import cures, gives, opened
from .town import handed


class Gone(Enum):
    """What a rule that is over waited on or ran."""

    NEED = "need"
    STORE = "store"
    JOB = "job"


def over_by(town: Town, rule: Rule) -> Gone | None:
    """Why it can never run again. None: it can."""
    waits = waits_of(rule)
    if any(isinstance(when, NeedIs) and _need_gone(town, when) for when in waits):
        return Gone.NEED
    if any(isinstance(when, OnStore) and _store_gone(town, when) for when in waits):
        return Gone.STORE
    return Gone.JOB if _runs_nothing(town, rule) else None


def stores_on(day: Day, n: int) -> bool:
    """Every store that the rule waits on has set it off. A need or a season among them isn't asked."""
    rule = day.rules[n]
    return (n in day.on or not isinstance(rule.when, OnStore)) and (n in day.and_on or not isinstance(rule.and_when, OnStore))


def live_taps(town: Town) -> list[tuple[int, CardId]]:
    """The job of each of the player's rules that names one and isn't over, by the rule's position, whether or not it holds."""
    rules = town.economy.days.get(PLAYER, Day(None)).rules
    return [(n, rule.card) for n, rule in enumerate(rules) if isinstance(rule, TapRule) and over_by(town, rule) is None]


def job_over(town: Town, card: Card) -> bool:
    """It is done, what it lived on ran out, or it ended with its stretch."""
    from ..hands.mixes import ran_out  # deferred: mixes -> here
    return (finished(town.economy.cards.get(card.id, CardState()), card) or ran_out(town, card.id)
            or not town.facts.holds(card.when) and any(town.facts.holds(s.ends) for s in town.plan.catalogue.stretches if s.id == card.stretch))


def goes_on_with(town: Town, rule: Rule, job: CardId) -> CardId | None:
    """The job that a rule on `job` goes on with from here on. Where another has that one's place by what the player did, that is the other, but only if it does for
    the rule what the old one did (1183). None: it doesn't, and the rule is over."""
    from ..hands.mixes import stops, took_place  # deferred: mixes -> here
    if not stops(town, job):
        return job
    old, new = (town.plan.catalogue.cards[card] for card in (job, took_place(town, job)[-1]))
    waits = waits_of(rule)
    asked = [when for when in waits if isinstance(when, OnStore | NeedIs)] or waits   # a season beside a store only says when
    return new.id if any(_serves(town, when, old, new) for when in asked) else None


def _serves(town: Town, when: RuleKind, old: Card, new: Card) -> bool:
    """A low store the new job fills, a high one it uses up, a need it ends. On anything else it gives something the old one gave."""
    match when:
        case OnStore(over=False):
            return gives(new, when.store, town.facts.holds)
        case OnStore():
            return new.standing is not None and any(store == when.store for store, _ in new.standing.takes)
        case NeedIs():
            return any(state == when.state and cures(town, need, new) for state, need in opened(town))
        case _:
            return any(gives(old, s, town.facts.holds) and gives(new, s, town.facts.holds) for s in town.plan.catalogue.named_stores)


def _need_gone(town: Town, when: NeedIs) -> bool:
    return all(need.id != when.state for need in town.plan.catalogue.town_needs) and handed(town)


def _store_gone(town: Town, when: OnStore) -> bool:
    """It would read as empty, and hold an "under" for good."""
    return when.store not in town.economy.stores and when.store in town.plan.left_behind and handed(town)


def _runs_nothing(town: Town, rule: Rule) -> bool:
    """Its job is over or gave its place to one that doesn't do what it is there for, or all of its mix's jobs are over. A mix that was emptied is the player's idle day, and is not over."""
    from ..hands.mixes import saved_shares  # deferred: mixes -> here
    cards = (rule.card,) if isinstance(rule, TapRule) else tuple(saved_shares(town, rule.mix))
    if isinstance(rule, TapRule) and goes_on_with(town, rule, rule.card) is None:
        return True
    return bool(cards) and all(job_over(town, town.plan.catalogue.cards[card]) for card in cards)
