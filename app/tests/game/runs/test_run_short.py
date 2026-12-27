"""Who a waiting run's card names, and whose place it leaves empty (EN89): iii-8's card over the real sheets."""
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.game.actions import Send
from ashfall_app.game.doing import Given, do
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.whole import shown
from ashfall_app.game.views.choices import CardView
from tests.economy.small import DAY, HOUR
from tests.game.runs.test_run_again import RUN, TWO, looked_in, on, sent_once, trip
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]


WILLIAM, RALPH = TWO
ISABELLA = PersonId("isabella")


def view_of(save: Save, made: Catalogue) -> CardView:
    read = replace(save, story=replace(save.story, unshown=()))
    return next(c for c in shown(read, made, Seam()).cards if c.card == RUN)


def line(save: Save, made: Catalogue) -> str:
    """The card's line, then who it says can't go."""
    card = view_of(save, made)
    named = (str(who).capitalize() for why in card.cannot_go for who, _ in why.people)
    return ". ".join((*named, *filter(None, (card.unmet_need,))))


def due(save: Save, made: Catalogue) -> Save:
    return on(looked_in(on(save, made, 3 * DAY), made), made, HOUR)


def test_a_lost_carriers_place_stays_empty_until_the_player_picks_somebody(made: Catalogue) -> None:
    save = story.with_states(on(sent_once(made), made, 2 * DAY), ralph_is="dead", pair_at="town")

    waiting = due(save, made)

    assert trip(waiting) is None and line(waiting, made) == "1 more needed"
    given = do(waiting, made, Send(RUN, (WILLIAM, ISABELLA)), Seam())
    assert isinstance(given, Given)
    went = trip(on(given.save, made, HOUR))
    assert went is not None and went.people == (WILLIAM, ISABELLA)
