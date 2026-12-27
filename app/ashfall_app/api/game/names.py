"""The written name of each id that a view holds."""
from collections.abc import Iterable, Mapping
from typing import Protocol

from ...engine.core.ids import CardId
from ...engine.core.segments import Segment
from ...game.views.choices import Asked, Progress as Done
from ...game.work import Named
from .base import Amount, Motion, Progress, Thing


class Worded(Protocol):
    @property
    def names(self) -> Mapping[tuple[Named, str], str]: ...

    @property
    def words(self) -> Mapping[str, str]: ...

    @property
    def halves(self) -> Mapping[CardId, tuple[Asked, ...]]: ...


class Names:
    """Raises KeyError for an id with no name, because an id is never shown."""

    def __init__(self, view: Worded) -> None:
        self._names = view.names
        self.words = view.words
        self.halves = view.halves

    def __call__(self, kind: Named, id: str) -> str:
        return self._names[kind, id]

    def thing(self, kind: Named, id: str) -> Thing:
        return Thing(id=id, name=self(kind, id))

    def maybe(self, kind: Named, id: str) -> str | None:
        """For a word the sheets may not have."""
        return self._names.get((kind, id))

    def listed(self, kind: Named, id: str) -> list[str]:
        """Words sent as `id/0`, `id/1` and on."""
        out = list[str]()
        while (said := self.maybe(kind, f"{id}/{len(out)}")) is not None:
            out.append(said)
        return out

    def maybe_thing(self, kind: Named, id: str) -> Thing | None:
        name = self.maybe(kind, id)
        return None if name is None else Thing(id=id, name=name)

    def things(self, kind: Named, ids: Iterable[str]) -> list[Thing]:
        return [self.thing(kind, i) for i in ids]

    def amounts(self, pairs: Iterable[tuple[str, int]]) -> list[Amount]:
        return [Amount(store=s, name=self(Named.STORE, s), one=self.maybe(Named.ONE_OF, s), units=u) for s, u in pairs]

    @staticmethod
    def progress(p: Done | None) -> Progress | None:
        return None if p is None else Progress(since=p.since, done_ms=p.done_ms, gain_ms=p.gain_ms, whole_ms=p.whole_ms)

    @staticmethod
    def motion(s: Segment) -> Motion:
        return Motion(since=s.start, value=s.start_value, rate=s.rate, limit=s.limit)
