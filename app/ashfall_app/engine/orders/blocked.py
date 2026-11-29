"""Why a rule that is on taps nothing: every tap it lists is refused by a dry Pause on its card, the one
loop.work.unmet_conditions turns into the refusal. Reads only."""
from dataclasses import dataclass
from enum import Enum

from ..core.ids import StoreId
from ..core.rules import Rules
from ..core.state import Save
from ..cards.full import refusing_pause
from ..mixes.spent import spent_stores
from .decisions import can_act
from .lanes import TapCard
from .orders import Latch, Order, rule_on


class BlockedBy(Enum):
    PAUSED = "paused"
    """The card holds a Pause: `store`, an input, ran dry, and a tap waits for it to be back at `resume_at`."""
    SPENT = "spent"
    """As PAUSED, but nothing in play can make `store` again (mixes.spent.spent_stores)."""


@dataclass(frozen=True)
class Blocked:
    why: BlockedBy
    store: StoreId
    resume_at: int


def order_blocked(save: Save, rules: Rules) -> tuple[Blocked | None, ...]:
    """order_blocked[i]: why save.orders[i], which is on, taps nothing: none of its actions runs or can act, and the
    first whose card holds a refusing Pause names it. None otherwise. Presentation only: evaluation reads can_act, which
    refuses a card for the same Pause."""
    return tuple(_blocked(save, rules, o, latch) for o, latch in zip(save.orders, save.latches))


def _blocked(save: Save, rules: Rules, order: Order, latch: Latch) -> Blocked | None:
    taps = [a for a in order.actions if isinstance(a, TapCard)]
    tapping = {ls.card for ls in save.lanes}
    if not rule_on(latch) or len(taps) != len(order.actions) or any(a.card in tapping or can_act(save, rules, a) for a in taps):
        return None
    for a in taps:
        pause = refusing_pause(save, rules, a.card)
        if pause is not None:
            return Blocked(BlockedBy.SPENT if pause.store in spent_stores(save, rules) else BlockedBy.PAUSED, pause.store, pause.resume_at)
    return None
