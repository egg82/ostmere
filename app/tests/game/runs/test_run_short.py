"""Who a waiting run's card names, and whose place it leaves empty (EN89): iii-8's card over the real sheets."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.game.actions import Send, Why
from ashfall_app.game.doing import Given, do
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.told import HurtView
from ashfall_app.game.show.whole import shown
from ashfall_app.game.views.choices import CardView
from tests.economy.small import DAY, HOUR
from tests.game.runs.test_run_again import RUN, TWO, hurt, looked_in, on, sent_once, trip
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


def test_a_carrier_who_can_come_back_is_named_as_the_one_who_cant_go(made: Catalogue) -> None:
    save = on(sent_once(made), made, 2 * DAY)
    save = on(hurt(save, RALPH, save.economy.time + 2 * DAY), made, DAY + HOUR)

    said = line(save, made)

    assert trip(save) is None and "Ralph" in said and "more needed" not in said


def test_a_lost_carriers_place_stays_empty_until_the_player_picks_somebody(made: Catalogue) -> None:
    save = story.with_states(on(sent_once(made), made, 2 * DAY), ralph_is="dead", pair_at="town")

    waiting = due(save, made)

    assert trip(waiting) is None and line(waiting, made) == "1 more needed"
    given = do(waiting, made, Send(RUN, (WILLIAM, ISABELLA)), Seam())
    assert isinstance(given, Given)
    went = trip(on(given.save, made, HOUR))
    assert went is not None and went.people == (WILLIAM, ISABELLA)


def test_with_both_carriers_lost_nobody_goes_and_two_are_needed(made: Catalogue) -> None:
    save = story.with_states(on(sent_once(made), made, 2 * DAY), ralph_is="dead", william_is="hollowed")

    waiting = due(save, made)

    assert trip(waiting) is None and line(waiting, made) == "2 more needed"


def test_a_run_between_two_with_everybody_well_says_nothing_of_the_party(made: Catalogue) -> None:
    assert line(on(sent_once(made), made, 2 * DAY), made) == ""


def with_her_as_carrier(made: Catalogue) -> Save:
    """Between two runs, with the camp's one of the pair picked while she lives in town."""
    save = story.with_states(on(sent_once(made), made, 2 * DAY), pair_at="town")
    cards = {**save.economy.cards, RUN: replace(save.economy.cards[RUN], next_party=(WILLIAM, ISABELLA))}
    return replace(save, economy=replace(save.economy, cards=cards))


@pytest.mark.parametrize("for_good", ["pair_changed", "pair_settled"])
def test_a_carrier_who_has_moved_to_the_camp_for_good_leaves_the_place_empty(made: Catalogue, for_good: str) -> None:
    save = story.with_states(with_her_as_carrier(made), pair_at="camp", **{for_good: True})

    waiting = due(save, made)

    assert trip(waiting) is None and line(waiting, made) == "1 more needed"


def test_a_carrier_who_is_at_the_camp_and_may_come_down_is_named(made: Catalogue) -> None:
    save = story.with_states(with_her_as_carrier(made), pair_at="camp")

    said = line(due(save, made), made)

    assert "Isabella" in said and "more needed" not in said


def waiting_on_a_hurt_carrier(made: Catalogue, **states: str) -> tuple[Save, int]:
    save = on(sent_once(made), made, 2 * DAY)
    until = save.economy.time + 2 * DAY
    return story.with_states(on(hurt(save, RALPH, until), made, DAY + HOUR), **states), until


def test_a_hurt_carrier_is_said_on_the_closed_card_with_the_times_the_open_one_counts(made: Catalogue) -> None:
    save, until = waiting_on_a_hurt_carrier(made)

    card = view_of(save, made)

    assert [(why.why, why.people) for why in card.cannot_go] == [(Why.HURT, ((RALPH, "hurt"),))]
    assert card.hurts == (HurtView(RALPH, until, until),) and card.unmet_need is None


def test_a_carrier_who_is_hurt_and_out_of_town_is_said_to_be_out_of_town(made: Catalogue) -> None:
    save, _ = waiting_on_a_hurt_carrier(made, ralph_is="post")
    run = made.cards[RUN]
    assert isinstance(run.doer, ByParty)
    anyone = replace(made, cards={**made.cards, RUN: replace(run, doer=replace(run.doer, leaves_out=()))})   # the run leaves out whoever is away

    card = view_of(save, anyone)

    assert [why.people for why in card.cannot_go] == [((RALPH, "gone"),)] and card.hurts == ()
