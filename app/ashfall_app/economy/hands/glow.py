"""The one card that the page marks as the next to tap (main's client/src/game/ledger/cues.ts, `glowTarget`)."""
from collections.abc import Iterable

from ...design.cards import Card
from ...engine.core.ids import CardId
from ..cards import state_of
from ..stages import under_way
from ..state import CardShare, Economy
from ..stores import Town
from .cut_in import fresh_glow, ordered, ready


def glowing(town: Town, shown: Iterable[Card]) -> CardId | None:
    """The first of `shown` that was never done, could be started were the hands free, and isn't put to work already."""
    return next((card.id for card in shown if fresh_glow(town, card)
                 and ready(town, card) and not _in_use(town.economy, card.id)), None)


def _in_use(economy: Economy, card: CardId) -> bool:
    """It is under way, or an entry of the queue, a rule or a mix has it, one that is off too."""
    return (under_way(state_of(economy, card)) or ordered(economy, card)
            or any(isinstance(part, CardShare) and part.card == card for mix in economy.mixes for part in mix.parts))
