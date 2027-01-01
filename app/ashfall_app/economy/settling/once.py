"""An answer worked out once for a town at one instant. Settling asks the same of the same town many times over."""
from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Any, Concatenate

from ...design.cards import Card
from ...design.until_change.same import Same
from ..state import Economy

if TYPE_CHECKING:
    from ..plan import Plan
    from ..stores import Town


KEPT = 6
"""Economies by the same facts."""
_ANSWERS = Same[list[tuple["Plan", Economy, dict[object, Any]]]]()


def _of(town: "Town") -> dict[object, Any]:
    known = _ANSWERS.of(town.made_at, list[tuple["Plan", Economy, dict[object, Any]]])
    for plan, economy, found in tuple(known):
        if plan is town.plan and (economy is town.economy or economy == town.economy):
            return found
    found = dict[object, Any]()
    known.insert(0, (town.plan, town.economy, found))
    del known[KEPT:]
    return found


def answers(town: "Town") -> dict[object, Any]:
    """All that was worked out of this economy by the facts it was made over, whichever `Town` asked. Settling goes to and fro, and comes back to
    an equal economy in another object."""
    kept = town.__dict__.get("answers")
    if kept is None:
        kept = town.__dict__["answers"] = _of(town)
    return kept


def by_facts[T](town: "Town", known: Same[dict[object, T]], of: object, work: Callable[[], T]) -> T:
    """An answer that goes by the facts and by which lines of the bill are unpaid, and by nothing else of the economy."""
    kept, key = known.of(town.facts.stands, dict[object, T]), (town.economy.unpaid, of)
    if key not in kept:
        kept[key] = work()
    return kept[key]


def once[**P, T](work: Callable[Concatenate["Town", P], T]) -> Callable[Concatenate["Town", P], T]:
    """For work over a town that changes nothing and gives what nobody changes. Of a card, the catalogue's own is meant.
    A town whose facts have changed since it was made holds answers from before that, so it is asked anew each time."""
    @wraps(work)
    def answer(town: "Town", *args: P.args, **kwargs: P.kwargs) -> T:
        if town.facts.stands is not town.made_at:
            return work(town, *args, **kwargs)
        known = answers(town)
        name = work, *(arg.id if isinstance(arg, Card) else arg for arg in args), *kwargs.items()
        if name not in known:
            known[name] = work(town, *args, **kwargs)
        return known[name]
    return answer
