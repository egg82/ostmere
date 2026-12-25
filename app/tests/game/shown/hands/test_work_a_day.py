"""`work_a_day` (SC24): beside the time left on a card under way that a mix feeds, how much work a day goes into it now.
Each case on one small save."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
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


@pytest.mark.parametrize("got", [
    lambda: said(mine=False),
    lambda: said(claimed=100),
    lambda: said(opening=True),
    lambda: said(state=CardState()),
    lambda: said(state=replace(UNDER_WAY, ends=9_000)),
], ids=["no_mix_has_it", "nobody_is_on_it", "in_the_opening", "not_under_way", "runs_by_the_clock"])
def test_the_rest_say_nothing(got: Callable[[], float | None]) -> None:
    assert got() is None


def test_the_page_is_sent_it() -> None:
    catalogue = made()
    got = wire_view(view(stretch(under_way(catalogue, mine=True), "later"), catalogue))
    assert [c.work_a_day for c in got.cards if c.card == SHED] == [24 * 3600]
