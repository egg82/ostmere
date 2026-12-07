"""The saved ends week two's chapters play on from (written by tools/chapter_saves.py and nothing else, outside the source
tree, one directory per chapter named by that chapter's key, keys.py; CI builds them and caches the lot, ci.yml `publish-ends`):
each push route's player at the end of week one and of every chapter after it, pickled, and typical's save at each of
those chapters' ends written under the rules without the chapters after it (rebased.py), as encoded text.

Where a chapter's saved end is absent, its play starts from the start (`available`); ASHFALL_REQUIRE_SAVED=1, which CI
sets, makes a missing one a failure instead. A key that is today's means today's inputs to that chapter's play are the ones
it was written from, so a stale end is a missing one; two checks look past the key, each failing with the command that
rewrites them (REWRITE):
- a chapter played on from the saved end before it ends where its own saved end says (tools/chapter_saves.py `recheck`,
  in the link job that keeps the end, and tests/weekone_saved for week one's ends, compared with the plays week one's job
  exports): the chain is checked link by link, each link at the cost of the chapter it plays;
- a saved rebased save decodes only under the rules it was written under (the envelope's rules digest), and its
  stamped inputs (rebased.inputs: the replayed decisions, the engine's source and the replay's, and the save its replay
  started from) are today's."""
import hashlib
import io
import json
import lzma
import os
import pickle
import random
import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ashfall_app.engine import Rules
from ashfall_app.engine.savefile.codec import rules_digest
from tests.daythree.play.chapter import Later
from tests.daythree.play.content import rules3
from tests.daytwo.play.player import DayTwoPlayer
from tests.weektwo import keys
from tests.weektwo.widen import shape_from, shape_of, widening

APP = Path(__file__).resolve().parents[2]
REWRITE = "PYTHONPATH=. python tools/chapter_saves.py --write   # from app/"
REQUIRE = "ASHFALL_REQUIRE_SAVED"
CONFIG = frozenset({"laters"})
"""A player's attributes that are code, not play: saved by reference and set from today's code at load, so not
compared (a chapter's own moves are closures, equal only to themselves)."""


def engine_digest() -> str:
    """A hex sha256 of the engine's source (it imports nothing but itself), in the form keys.py hashes it."""
    code = hashlib.sha256()
    for f in sorted((APP / "ashfall_app" / "engine").rglob("*.py")):
        code.update(f.name.encode() + b"\0" + keys.form(f))
    return code.hexdigest()


BASE_KEYS = "ASHFALL_BASE_KEYS"
"""A JSON file of chapter -> key: the keys the saves present were written under, for a run that plays a chapter on from
a base's saved end of the one before it (CI's pull-request slice, docs/engineering.md, "Scope and test budget"). The
chapters it lists are read from those keys, never checked against today's inputs; unset, every chapter's key is today's."""


def key(chapter: str) -> str:
    """The key `chapter`'s saved end is stored under (keys.py), or the base's where BASE_KEYS lists it."""
    named = os.environ.get(BASE_KEYS)
    if named:
        found = json.loads(Path(named).read_text()).get(chapter)
        if found:
            return str(found)
    return keys.key(chapter)


def root() -> Path:
    return Path(os.environ.get("ASHFALL_SAVES_ROOT") or Path.home() / ".cache" / "ashfall" / "chapter-saves")


PIECES = "pieces"
"""The directory under the saves root for the state a chapter's piece leaves the next link: an artifact, never cached."""


def prune(root: Path) -> list[str]:
    """Delete the directories under `root` that no chapter's key names today, keeping PIECES, and in the chapters' kept
    ones the readings and rebased saves derived by other code than today's (keys.derived), and the rebased saves written
    under other rules than today's (rebased_prefix); the names removed."""
    keyed = {key(c) for c in keys.ORDER}
    gone = sorted(d.name for d in root.iterdir() if d.is_dir() and d.name not in keyed | {PIECES}) if root.is_dir() else []
    for name in gone:
        shutil.rmtree(root / name)
    current = tuple(rebased_prefix() if kind == "rebased" else f"{kind}-{keys.derived(kind)}-" for kind in keys.DERIVED)
    stale = sorted(f for name in keyed if (root / name).is_dir() for f in (root / name).iterdir()
                   if f.name.startswith(tuple(f"{kind}-" for kind in keys.DERIVED)) and not f.name.startswith(current))
    for f in stale:
        f.unlink()
    return gone + [f"{f.parent.name}/{f.name}" for f in stale]


def golden(chapter: str) -> Path:
    """The directory holding `chapter`'s saved ends."""
    return root() / key(chapter)


def manifest(chapter: str) -> Path:
    return golden(chapter) / "manifest.json"


def available(chapter: str) -> bool:
    """Whether `chapter`'s saved ends are present. When not, False, so a caller plays from the start; under REQUIRE, an
    AssertionError instead."""
    found = manifest(chapter).exists()
    if not found and os.environ.get(REQUIRE):
        raise AssertionError(f"no saved ends for {chapter} in {golden(chapter)}: {REWRITE}")
    return found


def player_path(chapter: str, name: str) -> Path:
    return golden(chapter) / f"{chapter}-{name}.pickle.xz"


def rebased_prefix() -> str:
    """What every rebased save's name starts with today: the replay's code digest (keys.derived) and today's full rules'."""
    return f"rebased-{keys.derived('rebased')}-{rules_digest(rules3())[:12]}-"


def rebased_path(chapter: str) -> Path:
    """Under the rebased replay's code digest (keys.derived) and today's rules' digest as well as the chapter's key: the
    save's stamp (rebased.inputs) holds the checkpoint as encoded under today's full rules, whose envelope carries their
    digest, so an edit to any chapter's rules, which re-keys only that chapter and those after it, rewrites every
    rebased save from the kept end, as a change to the replay alone does; neither reads one written before."""
    return golden(chapter) / f"{rebased_prefix()}{chapter}.json"


def readings_path(chapter: str, step: int) -> Path:
    """The reading of `chapter`'s heavy step number `step` (verdicts.heavy_steps), a file of its own so that how the steps
    are grouped into jobs (tools/saves_plan.py) never changes which files exist. Under the readings' code digest
    (keys.derived) as well as the chapter's key, as a rebased save is."""
    return golden(chapter) / f"readings-{keys.derived('readings')}-{chapter}-{step}.json"


def days_path(chapter: str, name: str) -> Path:
    """The calendar days route `name`'s play has settled by `chapter`'s end (verdicts.days_at_end), counted from its saved
    end."""
    return golden(chapter) / f"days-{chapter}-{name}.json"


def saved_days(chapter: str, name: str) -> list[Counter[str]]:
    """The days saved at `chapter`'s end on route `name`, or [] where none are (a play from the start counts them all);
    under REQUIRE a saved end with no days beside it is a failure."""
    path = days_path(chapter, name)
    if not available(chapter):
        return []
    assert path.exists() or not os.environ.get(REQUIRE), f"no saved days at {path}: {REWRITE}"
    return read_days(chapter, name)


def read_days(chapter: str, name: str) -> list[Counter[str]]:
    """The days file at `chapter`'s end on route `name` as it is, [] where there is none."""
    path = days_path(chapter, name)
    return [Counter[str](d) for d in json.loads(path.read_text())["days"]] if path.exists() else []


def carried_days(chapter: str, name: str) -> Path:
    """The days file at `chapter`'s end on route `name`, which the end of a play on from it carries (verdicts.days_at_end);
    a failure naming it where absent, since counting those days again costs more than the play (day fifty-three's whenever
    end recounting its 56 days ran past a link job's 30-minute cap)."""
    path = days_path(chapter, name)
    if not path.exists():
        raise FileNotFoundError(f"event=chapter_saves.days_missing file={path} fix=the job that writes {chapter}'s end, or a "
                                f"link ending on a piece after it, hands it on (tools/chapter_saves.py); locally: {REWRITE}")
    return path


def days_json(days: list[Counter[str]]) -> str:
    return json.dumps({"days": [dict(sorted(d.items())) for d in days]}, indent=1) + "\n"


def saved_readings(chapter: str) -> dict[tuple[str, int], bool]:
    """Every saved reading of `chapter`'s heavy steps, by (visit label, step index)."""
    found: dict[tuple[str, int], bool] = {}
    for f in sorted(golden(chapter).glob(f"readings-{keys.derived('readings')}-{chapter}-*.json")):
        for label, i, decides in json.loads(f.read_text())["readings"]:
            found[str(label), int(i)] = bool(decides)
    return found


def readings_json(found: dict[tuple[str, int], bool]) -> str:
    return json.dumps({"readings": [[label, i, decides] for (label, i), decides in found.items()]}, indent=1) + "\n"


class _Out(pickle.Pickler):
    def __init__(self, f: io.BytesIO, rules: Rules, laters: object) -> None:
        super().__init__(f, protocol=5)
        self.persistent_id = _references(rules, laters)


def _references(rules: Rules, laters: object) -> Callable[[object], str | None]:
    """The persistent id of `rules`, and of `laters` when it is not None; None for any other object. A closure, not a
    method reading the pickler's attributes: the pickler calls it on every object it meets, over a hundred million
    times on a late chapter's end."""
    def reference(obj: object) -> str | None:
        if obj is rules:
            return "rules"
        if obj is laters and laters is not None:
            return "laters"
        return None
    return reference


class _In(pickle.Unpickler):
    def __init__(self, f: io.BytesIO, laters: tuple[Later, ...], rules: Rules) -> None:
        super().__init__(f)
        self.laters, self.rules = laters, rules
        self.instead: dict[type, type] = {}

    def persistent_load(self, pid: object) -> object:
        if pid == "rules":
            return self.rules
        if pid == "laters":
            return self.laters
        raise pickle.UnpicklingError(f"unknown reference {pid!r}")

    def find_class(self, module: str, name: str) -> type:
        found: type = super().find_class(module, name)
        return self.instead.get(found, found)


def dump_of(p: object, rules: Rules) -> bytes:
    """`p` pickled with `rules` and its chapters by reference, after the ids its Saves are aligned to (widen.Shape),
    compressed at lzma's preset 1, not its default 6: on a late chapter's end that is about 17 times faster and no
    larger."""
    f = io.BytesIO()
    out = _Out(f, rules, getattr(p, "laters", None))
    out.dump(shape_of(rules).as_json())
    out.dump(p)
    return lzma.compress(f.getvalue(), preset=1)


def dump(p: DayTwoPlayer) -> bytes:
    assert p.rules is rules3(), "a saved end plays on today's content"
    return dump_of(p, p.rules)


def load_of(data: bytes, laters: tuple[Later, ...], rules: Rules) -> object:
    """What `dump_of` wrote, on `rules` and given `laters`: each Save widened to `rules` where they add ids to the ones
    it was written under (widen.py)."""
    found = _In(io.BytesIO(lzma.decompress(data)), laters, rules)
    old = shape_from(found.load())
    if old != shape_of(rules):
        found.instead = widening(old, rules)
    return found.load()


def load_from(path: Path, laters: tuple[Later, ...]) -> DayTwoPlayer:
    """The player pickled at `path`, on today's rules and given `laters` (today's chapters)."""
    p = load_of(path.read_bytes(), laters, rules3())
    assert isinstance(p, DayTwoPlayer)
    return p


def load(chapter: str, name: str, laters: tuple[Later, ...]) -> DayTwoPlayer:
    """The saved player at `chapter`'s end on route `name`, on today's rules and given `laters` (today's chapters)."""
    return load_from(player_path(chapter, name), laters)


def exported_path(name: str) -> Path:
    """Where week one's job leaves route `name`'s play (tests/weekone/test_weekone_export.py), for the job that holds the
    saved week one to it (tests/weekone_saved). Under week one's key, so a play of other code is never read."""
    base = Path(os.environ.get("ASHFALL_WEEKONE_PLAYS") or Path.home() / ".cache" / "ashfall" / "week-one-plays")
    return base / key("week1") / f"week1-{name}.pickle.xz"


def differs(a: object, b: object, skip: frozenset[str] = frozenset()) -> list[str]:
    """The attributes, by name, on which two players' plays differ: every attribute but CONFIG and `skip`, a random
    generator by its state (it draws the play's later glances)."""
    va, vb = vars(a), vars(b)
    out = sorted((set(va) ^ set(vb)) - CONFIG)
    for k in sorted((set(va) & set(vb)) - CONFIG - skip):
        x, y = va[k], vb[k]
        same = x.getstate() == y.getstate() if isinstance(x, random.Random) else x == y
        if not same:
            out.append(k)
    return out


@dataclass(frozen=True)
class SavedRebased:
    inputs: str
    """rebased.inputs of the replay that wrote it."""
    text: str
    """The save as encode() wrote it under the rules without the chapters after its own."""


def rebased_text(chapter: str) -> SavedRebased:
    found = json.loads(rebased_path(chapter).read_text())
    return SavedRebased(str(found["inputs"]), str(found["text"]))


def rebased_json(saved: SavedRebased) -> str:
    return json.dumps({"inputs": saved.inputs, "text": saved.text}, indent=1) + "\n"


def manifest_json(chapter: str) -> str:
    return json.dumps({"chapter": chapter, "key": key(chapter), "rewrite": REWRITE}, indent=1) + "\n"
