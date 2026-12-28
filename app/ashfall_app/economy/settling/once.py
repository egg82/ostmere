"""An answer worked out once for a town at one instant. Settling asks the same of the same town many times over."""
from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps
from typing import TYPE_CHECKING, Concatenate

from ...design.cards import Card
from ...design.until_change.same import Same

if TYPE_CHECKING:
    from ..stores import Town


@dataclass(frozen=True, eq=False)
class _Instant:
    stands: object
    economy: object


def _one(was: object, now: object) -> bool:
    return isinstance(was, _Instant) and isinstance(now, _Instant) and was.stands is now.stands and was.economy is now.economy


def once[**P, T](work: Callable[Concatenate["Town", P], T]) -> Callable[Concatenate["Town", P], T]:
    """For work over a town that changes nothing and gives what nobody changes. Of a card, the catalogue's own is meant.
    A town whose facts have changed since it was made holds answers from before that, so it is asked anew each time."""
    kept = Same[dict[object, T]](6, _one)
    """By the facts' `stands` and the very economy: every `Town` over the two answers alike."""

    @wraps(work)
    def answer(town: "Town", *args: P.args, **kwargs: P.kwargs) -> T:
        if town.facts.stands is not town.made_at:
            return work(town, *args, **kwargs)
        known = kept.of(_Instant(town.made_at, town.economy), dict[object, T])
        name = *(arg.id if isinstance(arg, Card) else arg for arg in args), *kwargs.items()
        if name not in known:
            known[name] = work(town, *args, **kwargs)
        return known[name]
    return answer
