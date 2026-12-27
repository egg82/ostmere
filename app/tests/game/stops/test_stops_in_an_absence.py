"""How often the loop stops while a town on the real sheets is left for hours, with short bars that come round again and again. The stops are
counted, since a busy host can't change that number."""

import pytest

from ashfall_app.economy import loop


@pytest.fixture
def stops(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    out, events = list[int](), loop.events

    def counted(at: loop.Instant) -> list[int]:
        out.append(at.town.economy.time)
        return events(at)
    monkeypatch.setattr(loop, "events", counted)
    return out
