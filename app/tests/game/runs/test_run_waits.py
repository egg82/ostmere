"""What a run that goes by itself does while it waits (EN88, EN89): iii-8's card over the real sheets."""
from dataclasses import replace

from pytest import approx

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cardlife.comes_round import SEEN_AT
from ashfall_app.economy.cards import Wait, asks, waits
from ashfall_app.economy.stores import Town, amount_in, wanting
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.actions import Send
from ashfall_app.game.doing import Given, do
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.economy.small import DAY, HOUR
from tests.game.runs.test_run_again import RUN, looked_in, on, sent_once, trip, without
from tests.story.conftest import made

__all__ = ["made"]

A_SECONDS_FLOW = 10_000
"""In engine units: more than a second of the town eating moves, and far under one root."""


def town_of(save: Save, made: Catalogue) -> Town:
    return Seam().town(save.economy, made, facts_of(save, made, Seam()))


def piled(save: Save, made: Catalogue) -> set[str]:
    return {store for card, store in wanting(town_of(save, made)) if card == RUN}


def holding(save: Save, store: str) -> int:
    return amount_in(save.economy, StoreId(store))


def held(save: Save, store: str) -> int:
    """In the store and laid by for the run."""
    return holding(save, store) + save.economy.cards[RUN].pile.get(StoreId(store), 0)


def test_nothing_is_put_by_between_runs_and_the_pile_fills_once_it_is_due(made: Catalogue) -> None:
    between = without(on(sent_once(made), made, 2 * DAY), "clay")
    assert piled(between, made) == set() and between.economy.cards[RUN].pile == {}

    due = on(without(on(between, made, DAY - 1), "clay"), made, 2)

    assert "clay" in piled(due, made)


def test_a_later_run_short_of_roots_waits_and_its_row_says_so_until_they_are_there(made: Catalogue) -> None:
    save = without(on(sent_once(made), made, 3 * DAY - 1), "roots")
    save = on(save, made, 2)
    town = town_of(save, made)
    assert trip(save) is None and Wait.PILE in waits(town, made.cards[RUN])
    short = [s for s, n in asks(town, made.cards[RUN], None).items() if n > holding(save, s) + save.economy.cards[RUN].pile.get(s, 0)]
    assert short == ["roots"]

    price = asks(town, made.cards[RUN], None)[StoreId("roots")]
    stocked = {**save.economy.stores, StoreId("roots"): replace(save.economy.stores[StoreId("roots")], start_value=price)}
    after = on(replace(save, economy=replace(save.economy, stores=stocked)), made, HOUR)

    assert trip(after) is not None


def test_a_later_run_pays_that_days_price_out_of_the_stores_and_the_pile(made: Catalogue) -> None:
    save = on(sent_once(made), made, 3 * DAY - 1)
    price = asks(town_of(save, made), made.cards[RUN], None)
    assert price[StoreId("clay")] > 0 and price[StoreId("roots")] > 0

    went = on(save, made, 1)

    assert trip(went) is not None and went.economy.cards[RUN].pile.get(StoreId("roots"), 0) == 0
    for store, n in price.items():
        assert held(save, store) - held(went, store) == approx(n, abs=A_SECONDS_FLOW)


def unnoted(save: Save) -> Save:
    """As a save from before the visit was noted."""
    tallies = {k: v for k, v in save.economy.tallies.items() if k != SEEN_AT}
    return replace(save, economy=replace(save.economy, tallies=tallies))


def test_an_old_save_with_a_run_under_way_finishes_it_and_waits_for_a_visit(made: Catalogue) -> None:
    save = unnoted(sent_once(made))
    first = trip(save)
    assert first is not None

    home = on(save, made, 6 * DAY)

    assert trip(home) is None and home.economy.cards[RUN].last_trip == first
    assert trip(on(looked_in(home, made), made, HOUR)) is not None


def test_an_old_save_between_runs_goes_from_the_next_visit_on(made: Catalogue) -> None:
    save = unnoted(on(sent_once(made), made, 2 * DAY))

    due = on(save, made, 3 * DAY)

    assert trip(due) is None and Wait.DAYS in waits(town_of(due, made), made.cards[RUN])
    went = trip(on(looked_in(due, made), made, HOUR))
    assert went is not None
