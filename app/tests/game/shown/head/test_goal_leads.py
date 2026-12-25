"""A goal, what is waiting and a note lead somewhere only while that is on screen (SC2, SC44)."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.parts.tap import Lead, LeadTo
from ashfall_app.design.records import Slot
from ashfall_app.game.api import view
from ashfall_app.game.told import Beside, LinkTo
from tests.game.shown.test_view_small import begun, book


@pytest.mark.parametrize(("lead", "there"), [
    (Lead(LeadTo.CARD, "shed"), Beside(LinkTo.CARD, "shed")), (Lead(LeadTo.CARD, "late"), None),
    (Lead(LeadTo.OFFER, "o_ash"), None), (Lead(LeadTo.PLACE, "nowhere"), None), (None, None),
])
def test_the_goal_leads_to_what_is_on_screen(lead: Lead | None, there: Beside | None) -> None:
    made = book()
    goals = tuple(replace(line, leads=lead) for line in made.lines[Slot.GOAL])
    made = replace(made, lines={**made.lines, Slot.GOAL: goals})
    got = view(begun(made), made)
    assert got.goal_links == (() if there is None else (there,))
    sent = wire_view(got).goal
    assert sent is not None and (sent.leads and sent.leads.id) == (there and there.id)
