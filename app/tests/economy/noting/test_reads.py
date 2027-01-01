"""An answer that is kept by what it read is worked out anew once any one thing that it read is another."""
from collections.abc import Callable, Iterator, Mapping
from dataclasses import fields, replace
from typing import Any, TypeGuard

from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.noting.reads import ByReads
from ashfall_app.economy.state import CardState, Claim, Economy, Learned
from ashfall_app.engine.core.ids import CardId, SkillId, StoreId
from ashfall_app.engine.core.segments import Segment
from tests.economy.small import begun, small
from tests.economy.towns import holding

WHOLE = (Economy, CardState, Claim, Learned, Segment)
NEW = object()
"""In place of anything that isn't taken apart."""


def _mapping(of: Any) -> TypeGuard[Mapping[Any, Any]]:
    return isinstance(of, Mapping)


def _several(of: Any) -> TypeGuard[tuple[Any, ...]]:
    return type(of) is tuple


def _others(of: Any) -> Iterator[Any]:
    """`of` with one thing in it changed, for each thing in it."""
    if isinstance(of, WHOLE):
        for f in fields(of):
            yield from (replace(of, **{f.name: other}) for other in _others(getattr(of, f.name)))
    elif _mapping(of):
        yield {**of, "new": next(iter(of.values()), NEW)}
        for key, value in of.items():
            yield {k: v for k, v in of.items() if k != key}
            yield from ({**of, key: other} for other in _others(value))
    elif isinstance(of, tuple) and of and isinstance(of[0], Claim):
        yield from ((other, *of[1:]) for other in _others(of[0]))
    else:
        yield NEW


def _read(of: Any) -> object:
    if isinstance(of, WHOLE):
        return [_read(getattr(of, f.name)) for f in fields(of)]
    if _mapping(of):
        return {key: _read(value) for key, value in of.items()}
    return [_read(one) for one in of] if _several(of) else of


WAYS: tuple[Callable[[Economy], object], ...] = (
    _read,
    lambda economy: [len(getattr(economy, name)) for name in ("stores", "skills", "tallies", "worths", "spent")],
    lambda economy: ["new" in economy.stores, economy.tallies.get("new"), economy.cards.get(CardId("job"), CardState()).work is None, StoreId("wood") in economy.worths],
)


def test_whatever_was_read_is_read_again_once_it_is_another() -> None:
    bar = Segment(0, 5, 1, 9)
    job = CardState(pile={StoreId("wood"): 3}, work=bar)
    full = replace(holding(wood=4, fat=2), cards={CardId("job"): job}, claims=(Claim(EffectId("owed"), PLAYER, bar, 7),), tallies={"told": 1},
                   skills={SkillId("cut"): Learned(bar)}, worths={StoreId("wood"): bar}, spent={EffectId("gift"): 1})
    town = begun(full, small()).now().town
    full = town.economy
    ways: tuple[Callable[[Economy], object], ...] = (*WAYS, lambda economy: economy == full)
    for way in ways:
        anew = 0
        for other in _others(full):
            kept = ByReads(lambda asked, way=way: (way(asked.economy), object()))
            first = kept.of(town)
            assert first[0] == way(full) and kept.of(replace(town, economy=replace(full))) is first
            now = kept.of(replace(town, economy=other))
            assert now[0] == way(other), other
            anew += now is not first
        assert anew
