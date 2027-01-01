"""An answer about a town, kept for as long as the economy answers the same to everything that was asked of it. Amounts and the time move each
second, so which of them were read is noted as it is worked out. Every other field is compared whole, a new one too."""
from collections.abc import Callable, Iterator, Mapping
from dataclasses import fields, replace
from typing import TYPE_CHECKING, Any

from ...design.until_change.same import Same
from ...engine.core.segments import Segment
from ..state import CardState, Claim, Economy, Learned

if TYPE_CHECKING:
    from ..plan import Plan
    from ..stores import Town

KEPT = 8
"""Answers by the same facts."""
GONE, _MAP = object(), object()
type Step = tuple[Callable[[Any, Any], object], object]
type Path = tuple[Step, ...]
"""The way from an economy to one thing that was asked of it."""


def _at(of: Any, key: object) -> object:
    return of[key]


def _has(of: Mapping[object, object], key: object) -> bool:
    return key in of


def _get(of: Mapping[object, object], key: object) -> object:
    return of.get(key, GONE)


def _names(of: Mapping[object, object], _: None) -> object:
    return tuple(of)


def _whole(of: object, _: None) -> object:
    return of,


def _walked(economy: Economy, path: Path) -> object:
    found: object = economy
    for step, what in path:
        found = step(found, what)
    return found


def _answer(found: object) -> object:
    """Of what is asked further, only that it is there."""
    return _MAP if isinstance(found, Mapping) else type(found) if type(found) in _NOTING else found


class _Notes:
    def __init__(self, economy: Economy) -> None:
        self.economy, self.read = economy, dict[Path, object]()

    def ask(self, path: Path) -> Any:
        """What is there. It is noted before anything that is asked further of it."""
        found = _walked(self.economy, path)
        self.read[path] = _answer(found)
        if isinstance(found, Mapping):
            return _Map(self, path)
        return _noting(found, self, path) if type(found) in _NOTING else found


class _Map(Mapping[Any, Any]):
    def __init__(self, notes: _Notes, path: Path) -> None:
        self._notes, self._path = notes, path

    def get(self, key: object, default: Any = None) -> Any:
        found = self._notes.ask((*self._path, (_get, key)))
        return default if found is GONE else found

    def __getitem__(self, key: object) -> Any:
        if (found := self.get(key, GONE)) is GONE:
            raise KeyError(key)
        return found

    def __contains__(self, key: object) -> bool:
        return self._notes.ask((*self._path, (_has, key)))

    def __iter__(self) -> Iterator[Any]:
        return iter(self._notes.ask((*self._path, (_names, None))))

    def __len__(self) -> int:
        return len(self._notes.ask((*self._path, (_names, None))))


class _Asked:
    """A field whose reading is noted. It has a `__set__` so that it comes before what the object itself holds."""

    def __init__(self, name: str) -> None:
        self.step = getattr, name

    def __get__(self, of: Any, _: type | None = None) -> Any:
        return of.__dict__["_notes"].ask((*of.__dict__["_path"], self.step))

    def __set__(self, of: object, to: object) -> None:
        raise AttributeError(self.step[1])


def _class(of: type, *noted: str) -> type:
    """`of` with these fields noted. `replace` of one gives an `of`, and to compare one is to read it whole."""
    def same(self: Any, other: Any) -> bool:
        kept = self.__dict__
        whole, = kept["_notes"].ask((*kept["_path"], (_whole, None)))
        return whole == other

    def made(_: type, *args: Any, **kwargs: Any) -> Any:
        return of(*args, **kwargs)
    return type(of.__name__, (of,), {**{name: _Asked(name) for name in noted}, "__new__": made, "__eq__": same, "__hash__": None})


_MOVING = {Economy: ("time", "stores", "skills", "tallies", "worths", "spent", "pauses", "parted"), CardState: ("pile", "work"), Claim: ("work",)}
_NOTING: dict[type, Any] = {**{of: _class(of, *noted) for of, noted in _MOVING.items()},
                            **{of: _class(of, *(f.name for f in fields(of))) for of in (Learned, Segment)}}
_LEFT_OUT: dict[type, dict[str, None]] = {of: dict.fromkeys(noted) for of, noted in _MOVING.items()}


def _rest(one: object) -> Mapping[str, object]:
    return {**one.__dict__, **_LEFT_OUT[type(one)]}


def _held(economy: Economy) -> object:
    """All that is compared whole."""
    cards, claims = economy.cards, economy.claims
    return {**_rest(economy), "cards": [(card, _rest(state)) for card, state in cards.items()], "claims": [_rest(claim) for claim in claims]}


def _noting(one: Any, notes: _Notes, path: Path, **more: object) -> Any:
    made: Any = object.__new__(_NOTING[type(one)])
    made.__dict__.update(one.__dict__, _notes=notes, _path=path, **more)
    return made


def _noted(notes: _Notes) -> Economy:
    cards, claims = (getattr, "cards"), (getattr, "claims")
    return _noting(notes.economy, notes, (),
                   cards={card: _noting(state, notes, (cards, (_at, card))) for card, state in notes.economy.cards.items()},
                   claims=tuple(_noting(claim, notes, (claims, (_at, n))) for n, claim in enumerate(notes.economy.claims)))


class ByReads[T]:
    """For work over a town that changes nothing and gives what nobody changes, and none of what it was given."""

    def __init__(self, work: Callable[["Town"], T]) -> None:
        self._work, self._known = work, Same[list[tuple["Plan", object, dict[Path, object], T]]]()

    def of(self, town: "Town") -> T:
        if town.facts.stands is not town.made_at:
            return self._work(town)
        known, held = self._known.of(town.made_at, list[tuple["Plan", object, dict[Path, object], T]]), _held(town.economy)
        for plan, was, read, answer in tuple(known):
            if plan is town.plan and was == held and all(_answer(_walked(town.economy, path)) == found for path, found in read.items()):
                return answer
        notes = _Notes(town.economy)
        asked = replace(town, economy=_noted(notes))
        asked.__dict__["answers"] = {}   # one that is kept already would be given without its reads
        answer = self._work(asked)
        known.insert(0, (town.plan, held, notes.read, answer))
        del known[KEPT:]
        return answer
