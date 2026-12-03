"""The keys of a copied tree, as tools/pr_plan.py computes a base's, shared by the tests that copy trees
(tests/weektwo/saves/test_chapter_added.py, test_chapter_checks_added.py): a test file is imported under its own name by
pytest and again by an import of it, so what two files share lives here."""
import hashlib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from tools.pr_plan import Snap, snapshot

SNAPS: dict[str, Snap] = {}
"""Each snapshot made, by the digest of the files it was made from: a tree's keys are a function of its files alone, so a
tree another module copied the same way is not computed twice."""


def tree_digest(tree: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(tree.rglob("*")):
        if f.is_file():
            h.update(f.relative_to(tree).as_posix().encode() + b"\0" + f.read_bytes())
    return h.hexdigest()


def snap(tree: Path) -> Snap:
    """`tree`'s keys, computed as tools/pr_plan.py computes a base's: in a process of their own, which takes seconds."""
    digest = tree_digest(tree)
    if digest not in SNAPS:
        found = snapshot(tree)
        assert found is not None, "the copied tree computes no keys"
        SNAPS[digest] = found
    return SNAPS[digest]


def concurrently(*work: Callable[[], Any]) -> list[Any]:
    """What each of `work` returns, run together: the keys of a tree and a collection in another are processes that wait on
    nothing but the machine."""
    with ThreadPoolExecutor(len(work)) as pool:
        return [f.result() for f in [pool.submit(w) for w in work]]
