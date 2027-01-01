"""Which jobs a rule can name: for the refusals, and for the rules that are carried as a stretch ends."""
from ...design.ids import PLAYER, CrewId, PersonId
from ...economy.cards import state_of
from ...economy.stages import rule_takes
from ...economy.stores import Town
from ...engine.core.ids import CardId
from ..work import queues_as


def can_name(town: Town, who: PersonId | CrewId, name: CardId) -> bool:
    """On the player's own day, whatever `queues_as` something. On anybody else's, a line that a mix could take in."""
    card = town.plan.catalogue.cards[name]
    return queues_as(card, town.facts) is not None if who == PLAYER else rule_takes(state_of(town.economy, name), card, town.facts)
