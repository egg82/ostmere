"""The written name of each id that a view holds."""
from collections.abc import Iterable

from ...engine.core.segments import Segment
from ...game.screen import View
from ...game.work import Named
from .base import Amount, Motion, Thing


class Names:
    """Raises KeyError for an id with no name, because an id is never shown."""

    def __init__(self, view: View) -> None:
        self._names = view.names
        self.words = view.words

    def __call__(self, kind: Named, id: str) -> str:
        return self._names[kind, id]

    def thing(self, kind: Named, id: str) -> Thing:
        return Thing(id=id, name=self(kind, id))

    def things(self, kind: Named, ids: Iterable[str]) -> list[Thing]:
        return [self.thing(kind, i) for i in ids]

    def amounts(self, pairs: Iterable[tuple[str, int]]) -> list[Amount]:
        return [Amount(store=s, name=self(Named.STORE, s), units=u) for s, u in pairs]

    @staticmethod
    def motion(s: Segment) -> Motion:
        return Motion(since=s.start, value=s.start_value, rate=s.rate, limit=s.limit)
