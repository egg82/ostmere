"""The player's rule for who fills a job with one place, and why a job that has one waits (EN44)."""
from enum import Enum

from ...design.cards import ByParty, Card
from ...design.conditions import Atom, Fact, Facts, Op
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId
from ..cards import set_now, state_of
from ..skills.learning import skill_of
from ..skills.tops import NEW, reach
from ..stages import stays_put
from ..state import Me, PartyRule, Pick
from ..stores import Town
from ..went import HOME
from .odds import odds_now

OPENS = Atom(Fact.SEEN, "orders", Op.TRUE)


def can_rule(facts: Facts) -> bool:
    """The player can set rules."""
    return facts.holds(OPENS)


class Unfilled(Enum):
    """Why nobody goes on a job that a rule is to fill. The values are the page's own words for it."""

    NOBODY = "order_nobody"
    LAST = "order_last"
    YOU = "order_you"


def rule_for(town: Town, card: Card) -> PartyRule | None:
    """The player's rule, where it picks for this card now: a job with one place that doesn't wait for the player to send somebody.
    None where the player picks."""
    rule, doer = town.economy.orders.party, card.doer
    if rule is None or rule.who is Pick.HAND or not isinstance(doer, ByParty) or card.at_share or card.at_dawn:
        return None
    return rule if first(doer.slots, town.facts.holds) == 1 and not stays_put(town.plan.catalogue, card, town.facts) else None


def fills(town: Town, card: Card, rule: PartyRule, can: tuple[PersonId, ...], turns: bool) -> PersonId | Unfilled:
    """Which of those who can go, in the card's order, or why none of them does. `turns`: the card could ever take more than one, so
    that "never twice running" has somebody to take turns with."""
    if not can:
        return Unfilled.NOBODY
    out = rule.me is Me.NEVER or rule.me is Me.DARK and town.economy.time >= town.economy.dusk
    allowed = [p for p in can if p != PLAYER or not out]
    if not allowed:
        return Unfilled.YOU
    went = state_of(town.economy, card.id).last_trip
    left = [p for p in allowed if not (rule.twice and turns and went and p in went.people)]
    return min(left, key=lambda p: _rank(town, card, rule, p)) if left else Unfilled.LAST


def _rank(town: Town, card: Card, rule: PartyRule, person: PersonId) -> tuple[object, ...]:
    """Lowest goes. `min` keeps the first of equals, and so the card's order."""
    rested, best = (town.economy.tallies.get(HOME + person, -1),), _good(town, card, person)
    return (*rested, *best) if rule.who is Pick.RESTED else (*best, *rested)


def _good(town: Town, card: Card, person: PersonId) -> tuple[object, ...]:
    """The chance in all of what harms, then of what is worst. Whoever nothing can come of it for is after everybody else. On a card
    with no odds, the level: only the player has any."""
    if card.outcomes:
        chances = dict(odds_now(town, card, (person,), set_now(card, town.facts)).chances)
        return not chances, sum(chances.get(o.id, 0) for o in card.outcomes if o.harms), sum(chances.get(o.id, 0) for o in card.outcomes if o.worst)
    skill = skill_of(card, town.facts)
    return (-reach(town.economy.skills.get(skill, NEW), town.plan.catalogue.effects).level if skill and person == PLAYER else 0,)
