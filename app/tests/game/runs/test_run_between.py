"""What a run's card says between two goes (EN89): iii-8's card over the real sheets."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cards import Wait
from ashfall_app.game.actions import Send
from ashfall_app.game.api import party
from ashfall_app.game.doing import Given, do
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView, Party
from tests.economy.small import DAY, HOUR
from tests.game.runs.test_run_again import RUN, TWO, on, sent_once, trip
from tests.game.runs.test_run_short import due, view_of
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]


def next_goes(save: Save) -> int:
    """Three days after the last one left, which is home again by the second day."""
    went = save.economy.cards[RUN].last_trip
    assert went is not None
    return went.left_at + 3 * DAY


def test_between_two_runs_the_card_says_when_it_goes_again(made: Catalogue) -> None:
    save = on(sent_once(made), made, 2 * DAY)

    card: CardView = view_of(save, made)

    assert card.unmet_need is None and card.goes_at == next_goes(save)


def test_an_empty_place_stands_with_the_time(made: Catalogue) -> None:
    save = story.with_states(on(sent_once(made), made, 2 * DAY), **{f"{TWO[1]}_is": "dead"})

    card = view_of(save, made)

    assert (card.unmet_need, card.goes_at) == ("1 more needed", next_goes(save))


def test_no_time_is_said_once_the_days_are_over(made: Catalogue) -> None:
    save = due(story.with_states(on(sent_once(made), made, 2 * DAY), **{f"{TWO[1]}_is": "dead"}), made)

    assert trip(save) is None and view_of(save, made).goes_at is None


def test_no_time_is_said_where_the_player_has_stopped_the_runs(made: Catalogue) -> None:
    given = do(on(sent_once(made), made, 2 * DAY), made, Send(RUN, ()), Seam())

    assert isinstance(given, Given)
    assert view_of(on(given.save, made, HOUR), made).goes_at is None


def test_between_two_runs_the_party_says_that_the_days_are_what_it_waits_for(made: Catalogue) -> None:
    save = on(sent_once(made), made, 2 * DAY)

    got = party(replace(save, story=replace(save.story, unshown=())), made, RUN, TWO)

    assert isinstance(got, Party) and got.refusal is not None and got.refusal.waits == (Wait.DAYS,)
