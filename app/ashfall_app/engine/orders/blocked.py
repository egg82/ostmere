"""Why a rule that is on cannot tap: its card is a runner of the running mix that holds a Pause, so a tap of it is
refused until the store comes back (loop.work.unmet_conditions). Reads only."""
from dataclasses import dataclass
from enum import Enum

from ..core.ids import StoreId
from ..core.rules import Rules
from ..core.state import Save
from ..loop.rates import Running, running
from ..modifiers.modifiers import RunKind
from .decisions import can_act
from .lanes import TapCard
from .orders import Latch, Order, rule_on


class BlockedBy(Enum):
    MIX_PAUSED = "mix_paused"
    """The card runs in the running mix and is paused: `store`, an input, ran dry, and a tap waits for it to return."""
    MIX_SPENT = "mix_spent"
    """As MIX_PAUSED, but nothing in play can make `store` again (design/mixes/spent.txt, "SPENT")."""


@dataclass(frozen=True)
class Blocked:
    why: BlockedBy
    store: StoreId


_BY_RUN = {RunKind.PAUSED: BlockedBy.MIX_PAUSED, RunKind.SPENT: BlockedBy.MIX_SPENT}


def order_blocked(save: Save, rules: Rules) -> tuple[Blocked | None, ...]:
    """order_blocked[i]: why save.orders[i], which is on, taps nothing: none of its actions runs or can act, and the first
    that is a card of the running mix held by a Pause names it. None otherwise. Presentation only: evaluation reads
    can_act, which refuses a card holding the same Pause."""
    now = running(save, rules)
    return tuple(_blocked(save, rules, now, o, latch) for o, latch in zip(save.orders, save.latches))


def _blocked(save: Save, rules: Rules, now: Running, order: Order, latch: Latch) -> Blocked | None:
    taps = [a for a in order.actions if isinstance(a, TapCard)]
    tapping = {ls.card for ls in save.lanes}
    if not rule_on(latch) or len(taps) != len(order.actions) or any(a.card in tapping or can_act(save, rules, a) for a in taps):
        return None
    for a in taps:
        run = now.runs.get(a.card)
        if run is not None and run.kind in _BY_RUN and run.store is not None:
            return Blocked(_BY_RUN[run.kind], run.store)
    return None
