"""The opening's journal: every line whose time has come is written, each once."""
import pytest

from ashfall_app.design.records import Slot
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from tests.game.opening.test_handover import PLAYS, before, looked_in, made


@pytest.mark.parametrize("play", PLAYS)
def test_every_line_that_holds_at_the_end_is_written_once(play: str) -> None:
    now = looked_in(before(play))
    facts = facts_of(now, made(), Seam())
    holds = sorted(line.id for line in made().lines[Slot.JOURNAL] if line.stretch == "i-0" and facts.holds(line.when))
    assert len(holds) >= 7
    assert sorted(said.line for said in now.story.journal) == holds
