"""Every town's save decoded and written nowhere, at start (`main.wire`), so that a build that can't read one never turns ready.
One of a later format is not this build's to read (a rollback), and is counted apart. One that names what only a later build's catalogue
has is counted as read, since it stops nothing for the others: whoever asks for it is told to ask again (stored.py)."""
import logging
import time
from dataclasses import dataclass

from sqlalchemy import Engine

from ... import logs
from ...db import towns as rows
from ...game.save import LaterFormatError, SaveFormatError, decode
from ...game.versions import RELEASED
from .phases import who

_log = logging.getLogger("ashfall.saves")
BATCH = 100


@dataclass(frozen=True)
class Checked:
    total: int
    ok: int
    failed: int
    newer: int

    @property
    def bars(self) -> bool:
        """This build may not start. Before the release no town is kept, so one it can't read bars nothing."""
        return RELEASED and self.failed > 0


def check(engine: Engine, batch: int = BATCH) -> Checked:
    t0 = time.perf_counter()
    total = ok = failed = later = 0
    with engine.connect() as conn:
        for account, state in rows.kept_towns(conn, batch):
            total += 1
            try:
                decode(state)
                ok += 1
            except LaterFormatError:
                later += 1
            except SaveFormatError:
                failed += 1
                logs.error(_log, "town.check_failed", account=who(account))
    done = Checked(total=total, ok=ok, failed=failed, newer=later)
    logs.emit(_log, logging.ERROR if failed else logging.INFO, "towns.check", total=total, ok=ok, failed=failed,
              newer=later, ms=int((time.perf_counter() - t0) * 1000))
    return done
