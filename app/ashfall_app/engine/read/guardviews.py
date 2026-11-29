"""View.order_guards: one GuardView per guard of each order, as the engine reads it now."""
from ..core.rules import Rules
from ..core.state import Save
from ..orders.orders import AfterTime, Condition, StoreValue, guard_latches
from ..orders.sharelevels import read_levels
from .viewparts import GuardView


def order_guards(save: Save, rules: Rules) -> tuple[tuple[GuardView, ...], ...]:
    def lets_go(cond: Condition) -> int | None:
        if isinstance(cond, AfterTime) or not isinstance(cond.subject, StoreValue):
            return None
        return read_levels(save, rules, cond).release
    return tuple(tuple(GuardView(on, lets_go(g)) for g, on in zip(o.unless, guard_latches(latch)))
                 for o, latch in zip(save.orders, save.latches))
