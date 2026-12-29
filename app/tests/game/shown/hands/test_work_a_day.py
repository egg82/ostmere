"""`work_a_day` (SC24): beside the time left on a card under way that a mix feeds, how much work a day goes into it now.
Each case on one small save."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import OPENING, StretchId
from ashfall_app.economy.state import CardState
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.shown.hands.test_nobody_on import UNDER_WAY, made, under_way
from tests.game.shown.test_view_small import SHED


def stretch(save: Save, *after: str) -> Save:
    """The opening and what has opened after it."""
    return replace(save, story=replace(save.story, opened=frozenset({OPENING, *map(StretchId, after)})))


def said(claimed: int = 0, state: CardState = UNDER_WAY, mine: bool = True, opening: bool = False) -> float | None:
    catalogue = made(claimed=claimed)
    save = under_way(catalogue, state, mine=mine)
    [card] = [c for c in view(stretch(save, *([] if opening else ["later"])), catalogue).cards if c.card == SHED]
    return card.work_a_day


@pytest.mark.parametrize(("claimed", "hours"), [(0, 24), (40, 14), (93, 1.5), (95, 1), (99, 0.5)],
                         ids=["the_whole_day", "to_the_hour", "to_the_half_under_two", "down_to_the_half", "never_nought"])
def test_a_card_that_the_mix_feeds_says_the_hours_that_go_into_it(claimed: int, hours: float) -> None:
    assert said(claimed) == hours * 3600
