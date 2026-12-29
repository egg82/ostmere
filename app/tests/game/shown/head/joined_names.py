"""What a mix that the player hasn't named may be called: the names of its jobs that are open to the player, joined (SC37). Worked out a second
time, as all of `leaks` is, so that the name of a job of later on in it is a leak."""
from collections.abc import Callable, Collection, Iterator

from ashfall_app.economy.state import CardShare, Mix
from ashfall_app.engine.core.ids import CardId, MixId

LONGEST = 40
type Words = Callable[[CardId], Collection[str]]


def joined_names(mixes: tuple[Mix, ...], words: Words, idle: str) -> Iterator[str]:
    """`words` are the names that may stand for a job in it, none for one that may not be named."""
    by = {m.id: m for m in mixes}
    for mix in mixes:
        if not mix.name:
            for name in _named(by, mix.id, words, idle, ()):
                yield from (name, *(f"{name} {n}" for n in range(2, len(mixes) + 1)))


def _named(by: dict[MixId, Mix], mix: MixId, words: Words, idle: str, inside: tuple[MixId, ...]) -> set[str]:
    if by[mix].name:
        return {by[mix].name}
    rows: set[tuple[str, ...]] = {()}
    for part in by[mix].parts:
        if isinstance(part, CardShare):
            may = set(words(part.card))
        else:
            may = _named(by, part.mix, words, idle, (*inside, mix)) if part.mix in by and part.mix not in (*inside, mix) else set[str]()
        if may:   # two parts that are one job by now are named once
            rows = {row if word in row else (*row, word) for row in rows for word in may}
    return {" + ".join(row)[:LONGEST].strip() or idle for row in rows}
