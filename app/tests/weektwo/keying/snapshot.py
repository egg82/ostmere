"""keys.py's output for a tree, computed through the session's memo (tests/memo.py): `python -m tests.weektwo.keying.snapshot`
prints what `python -m tests.weektwo.keys` prints, byte for byte, without redoing what another process of the session
did on the same files. The tests that copy the tree and ask for the keys there (saves/test_chapter_added.py) run this,
since each copy would otherwise hash 400 files and build the rules through every chapter again, for a result that moves
by one file.

Nothing of keys.py or shape.py is edited (keys.py is play code: an edit re-keys every chapter). `install` wraps three
steps in front of them, each a function of the bytes it reads:
- `keys.form`, a file's form, kept by the sha256 of the file;
- `keys.imports_of`, the modules a file imports, kept by its path and sha256;
- `shape.rules_through`, the rules through each day, where a state whose day files, loader and code were seen before
  gives its ids from the memo instead of being merged, expanded and built. Of a state keys reads only its ids, and, of
  the last, the whole rules, which is always built.
`keys.shapes`' answer is kept whole under the digest of every input too. The memo is empty at the first process, which
does the work as keys.py does it."""
import contextlib
import hashlib
import json
import zlib
from collections.abc import Callable, Generator, Sequence
from dataclasses import make_dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tests import memo
from tests.weektwo import keys
from tests.weektwo.keying import shape


CODE: list[str] = []
"""The code digest while `remembering`: no file of it changes within the block, and it reads every file of the application."""


def named(*parts: Any) -> str:
    return hashlib.sha256(repr(parts).encode()).hexdigest()


def chain(days: Sequence[Path]) -> list[str]:
    """For each day file, a digest of the code (the day files and their order apart, which are hashed here), this file and
    shape.py, the opening, the closing and every day file up to it."""
    if not CODE:
        CODE.append(memo.code_digest("rules/days"))
    code = CODE[0]
    h = hashlib.sha256(code.encode() + Path(__file__).read_bytes() + Path(shape.__file__).read_bytes())
    for f in (shape.OPENING, *shape.CLOSING):
        h.update(f.read_bytes() + b"\0")
    found: list[str] = []
    for f in days:
        h.update(f.read_bytes() + b"\0")
        found.append(h.copy().hexdigest())
    return found


def formed(real: Callable[[Path], bytes]) -> Callable[[Path], bytes]:
    held: dict[str, bytes] = {}

    def form(f: Path) -> bytes:
        if f.suffix not in keys.FORMS:
            return real(f)
        name = named(f.suffix, hashlib.sha256(f.read_bytes()).digest())
        if name not in held:
            data = memo.get("form", name)
            if data is None:
                held[name] = real(f)
                memo.put("form", name, zlib.compress(held[name], 1))
            else:
                held[name] = zlib.decompress(data)
        return held[name]
    return form


def imports(real: Callable[[Path], tuple[str, ...]]) -> Callable[[Path], tuple[str, ...]]:
    held: dict[Path, tuple[str, ...]] = {}

    def imports_of(f: Path) -> tuple[str, ...]:
        if f not in held:
            name = named(f.relative_to(keys.APP), hashlib.sha256(f.read_bytes()).digest())
            data = memo.get("imports", name)
            held[f] = tuple(json.loads(data)) if data is not None else real(f)
            if data is None:
                memo.put("imports", name, json.dumps(held[f]).encode())
        return held[f]
    return imports_of


class Pending:
    """A state's closing chapters not yet merged on: `shape.merge` returns one, and the build merges only a state it builds."""

    def __init__(self, state: Any, chapters: tuple[Any, ...]):
        self.state, self.chapters = state, chapters


def remembered(ids: dict[str, list[str]]) -> Any:
    """What `shape.ids` reads of rules built earlier: a field per list of ids, each id on an object with an `id`."""
    kind = make_dataclass("Remembered", [(name, tuple) for name in ids])
    return kind(**{name: tuple(SimpleNamespace(id=i) for i in found) for name, found in ids.items()})


def walking(real: Callable[..., list[Any]]) -> Callable[..., list[Any]]:
    """`shape.rules_through`, building only the states the memo has not seen from the same files (a state `keys` reads
    nothing of but its ids, and every state's ids are a function of its chain)."""
    def rules_through(opening: Any, days: Sequence[Path]) -> list[Any]:
        names = chain(days)
        count = iter(range(len(days)))
        merge, expansions, build = shape.merge, shape.with_expansions, shape.build_rules

        def lazy_merge(state: Any, chapter: Any) -> Pending:
            return Pending(state.state, (*state.chapters, chapter)) if isinstance(state, Pending) else Pending(state, (chapter,))

        def numbered(state: Pending) -> tuple[int, Pending]:
            return next(count), state

        def built(counted: tuple[int, Pending]) -> Any:
            n, pending = counted
            data = memo.get("state", names[n]) if n < len(days) - 1 else None
            if data is not None:
                return remembered(json.loads(data))
            state = pending.state
            for chapter in pending.chapters:
                state = merge(state, chapter)
            rules = build(expansions(state))
            memo.put("state", names[n], json.dumps(shape.ids(rules)).encode())
            return rules

        with patched(shape, merge=lazy_merge, with_expansions=numbered, build_rules=built):
            return real(opening, days)
    return rules_through


def walked(real: Callable[[], dict[str, str]]) -> Callable[[], dict[str, str]]:
    """`keys.shapes` with its whole answer kept under the digest of every file it reads."""
    kept: list[dict[str, str]] = []

    def shapes() -> dict[str, str]:
        if kept:
            return kept[0]
        name = named(chain((*shape.DAYS, *shape.IN_WRITING))[-1], [(c, keys.DAY_FILES[c][-1]) for c in keys.ORDER])
        data = memo.get("shapes", name)
        if data is not None:
            kept.append(json.loads(data))
            return kept[0]
        kept.append(real())
        memo.put("shapes", name, json.dumps(kept[0]).encode())
        return kept[0]
    return shapes


@contextlib.contextmanager
def patched(module: Any, **attrs: Any) -> Generator[None]:
    before = {name: getattr(module, name) for name in attrs}
    for name, value in attrs.items():
        setattr(module, name, value)
    try:
        yield
    finally:
        for name, value in before.items():
            setattr(module, name, value)


@contextlib.contextmanager
def remembering() -> Generator[None]:
    """keys.py and shape.py with the memo in front of the slow steps, for the block."""
    CODE.clear()
    with patched(keys, form=formed(keys.form), imports_of=imports(keys.imports_of), shapes=walked(keys.shapes)), \
            patched(shape, rules_through=walking(shape.rules_through)):
        try:
            yield
        finally:
            CODE.clear()


def main() -> None:
    with remembering():
        print(json.dumps({"shared": keys.shared(), "own": {c: keys.own(c) for c in keys.ORDER},
                          "key": {c: keys.key(c) for c in keys.ORDER}, "derived": {k: keys.derived(k) for k in keys.DERIVED},
                          "checks": keys.checks()}))


if __name__ == "__main__":
    main()
