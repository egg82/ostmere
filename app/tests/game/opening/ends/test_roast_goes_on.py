"""872: a job that outlives the opening goes on by itself, whatever of the opening's it needed: the hand-over forgets those jobs."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.stages import needs_met
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from tests.game.past_opening import past_opening
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]


def lacks(town: Town, made: Catalogue) -> set[CardId]:
    """Of the jobs that outlive the opening, those that need what isn't so."""
    return {card for card in made.heirs if not needs_met(state_of(town.economy, card), made.cards[card], town.facts)}


def test_no_job_that_outlives_the_opening_waits_for_one_that_ended_with_it(made: Catalogue) -> None:
    town = desk(past_opening(small.new(made), made), made, Seam()).at.town
    assert not lacks(town, made)


def test_in_the_opening_it_still_waits_for_it(made: Catalogue) -> None:
    town = desk(small.new(made), made, Seam()).at.town
    assert CardId("cook_roots") in lacks(town, made)
