"""One log line for each phase of a request, with its time. Counts, ids of actions and the account's tag alone: never a line, a name or
the save."""
import logging
import time
from collections.abc import Generator
from contextlib import contextmanager

from ... import logs

log = logging.getLogger("ashfall.towns")


def who(account_id: int) -> str:
    return logs.tag(f"account:{account_id}")


@contextmanager
def phase(name: str, account_id: int, **fields: object) -> Generator[dict[str, object]]:
    """What the block puts into the dict it is given goes on the line. A block that raises is logged too."""
    began, more = time.perf_counter(), dict(fields)
    try:
        yield more
    except Exception as ex:
        logs.warning(log, "town.phase", phase=name, account=who(account_id), ms=_ms(began), failed=type(ex).__name__, **more)
        raise
    logs.info(log, "town.phase", phase=name, account=who(account_id), ms=_ms(began), **more)


def _ms(began: float) -> int:
    return int((time.perf_counter() - began) * 1000)
