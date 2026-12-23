"""A tap while another card has the player's hands (main's design/orders/cure-cut-in.txt, "CURE CUT-IN")."""
from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..state import Day
from ..stores import Town


def busy_with(town: Town) -> CardId | None:
    """The card that a tap has the hands on. A line that a rule or an entry runs gives them up to any tap, and its count is kept."""
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    if tap is None or town.plan.catalogue.cards[tap].standing:
        return None
    return tap if town.facts.holds(town.plan.catalogue.cards[tap].when) else None
