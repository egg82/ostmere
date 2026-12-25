"""The player's rule for who fills a job with one place, and why a job that has one waits (EN44)."""
from enum import Enum

from ...design.cards import ByParty, Card
from ...design.conditions import Atom, Fact, Facts, Op
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId
from ..cards import set_now, state_of
from ..skills.learning import skill_of
from ..skills.tops import NEW, reach
from ..state import Economy, Me, PartyRule, Pick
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


def one_place(town: Town, card: Card) -> bool:
    """A job that a rule can fill."""
    return isinstance(card.doer, ByParty) and not card.at_share and not card.at_dawn and first(card.doer.slots, town.facts.holds) == 1


def by_every_job(town: Town, card: Card) -> bool:
    """The rule for every job with one place is for this one too, as things stand: it leaves alone a card that waits for the player."""
    return isinstance(card.doer, ByParty) and one_place(town, card) and not town.facts.holds(card.doer.waits)


def rule_of(economy: Economy, card: CardId | None) -> PartyRule | None:
    return next((rule for rule in economy.orders.parties if rule.card == card), None)


def rule_for(town: Town, card: Card) -> PartyRule | None:
    """The rule that picks for this card now. None where the player does."""
    if not one_place(town, card):
        return None
    rule = rule_of(town.economy, card.id) or (rule_of(town.economy, None) if by_every_job(town, card) else None)
    return rule if rule and rule.who is not Pick.HAND else None


def fills(town: Town, card: Card, rule: PartyRule, can: tuple[PersonId, ...]) -> PersonId | Unfilled:
    """Which of those who can go, in the card's order, or why none of them does."""
    if not can:
        return Unfilled.NOBODY
    out = rule.me is Me.NEVER or rule.me is Me.DARK and town.economy.time >= town.economy.dusk
    allowed = [p for p in can if p != PLAYER or not out]
    if not allowed:
        return Unfilled.YOU
    went = state_of(town.economy, card.id).last_trip
    left = [p for p in allowed if not (rule.twice and went and p in went.people)]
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
