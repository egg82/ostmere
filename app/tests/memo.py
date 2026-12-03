"""Results of slow, pure steps (a file's form, the rules a day's state builds) kept on disk for the test processes of one
session, so the subprocess a test starts in a copy of the tree (tests/weektwo/keying/snapshot.py) does not redo what the
session already did. Off unless MEMO_ENV names a directory (tests/weektwo/conftest.py sets it for a session): a run
without it computes everything, as before.

An entry is named by a digest of what its value is a function of; `code_digest` is the part the entries that build rules
share, the application's source and the interpreter, so an edited rule or a new library version reads nothing an older
one wrote."""
import hashlib
import os
import sys
import tempfile
from pathlib import Path

MEMO_ENV = "OSTMERE_MEMO_DIR"
APP = Path(__file__).resolve().parents[1]


def directory() -> Path | None:
    named = os.environ.get(MEMO_ENV)
    return Path(named) if named else None


def code_digest(apart: str = "") -> str:
    """The sha256 of every file of the application's package, by path under it, and of the interpreter and pydantic,
    read fresh since a test may edit the files it copies; the files under `apart` (a path under the package) are left
    out, for the caller that names them itself."""
    import pydantic
    h = hashlib.sha256(f"{sys.version}\0{pydantic.VERSION}\0".encode())
    left = APP / "ashfall_app" / apart if apart else None
    for f in sorted((APP / "ashfall_app").rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and not (left and f.is_relative_to(left)):
            h.update(f.relative_to(APP).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def get(kind: str, name: str) -> bytes | None:
    root = directory()
    if root is None:
        return None
    try:
        return (root / kind / name).read_bytes()
    except OSError:
        return None


def put(kind: str, name: str, data: bytes) -> None:
    """Written whole or not at all: a reader in another process never sees half an entry."""
    root = directory()
    if root is None:
        return
    target = root / kind / name
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(tmp, target)
