"""The carts of charcoal the town buys (EN164): ii-4's card over the real sheets. Whole, once in seven dawns, by the number set."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.economy.limits import pot
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import Town, amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import ChangeSetting
from ashfall_app.game.api import view
from ashfall_app.game.doing import Given, do
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.seen import card_looks
from ashfall_app.story.state import Since
from tests.economy.small import DAY
from tests.game.joined import start
from tests.game.runs.test_run_again import looked_in, on
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]

CARD, CARTS = CardId("hers_sales"), StateId("hers_carts")
MEALS, CHARCOAL = StoreId("meals"), StoreId("charcoal")


def bought(made: Catalogue, meals: int) -> Save:
    """Marian sells by the cart, and the player has looked in. Nothing is set."""
    save = start(made, meals=meals, dry_wood=900)
    save = story.with_states(save, burner_terms="hers")
    seen = {**save.story.seen, BeatId("post_stands"): Since(0, 0), BeatId("news"): Since(0, 0)}
    return looked_in(replace(save, story=replace(save.story, opened=save.story.opened | {"ii-4"}, seen=seen)), made)


def emptied(save: Save) -> Save:
    economy = save.economy
    return replace(save, economy=replace(economy, stores={**economy.stores, CHARCOAL: put(0, economy.time)}))


def has(save: Save, store: StoreId) -> float:
    return amount_in(save.economy, store) / QUANTITY_SCALE


def setting(save: Save, made: Catalogue, carts: int) -> Save:
    given = do(save, made, ChangeSetting(CARD, CARTS, carts), Seam())
    assert isinstance(given, Given), given
    return given.save


def paid(save: Save, made: Catalogue, carts: int) -> tuple[Save, tuple[float, float]]:
    """The save with `carts` set, and the meals gone and the charcoal come at that instant."""
    before = emptied(save)
    after = setting(before, made, carts)
    return after, (has(before, MEALS) - has(after, MEALS), has(after, CHARCOAL))


def came(save: Save, made: Catalogue, days: int) -> list[int]:
    """The days, of the next `days`, at whose dawn charcoal came in."""
    out = list[int]()
    for day in range(1, days + 1):
        save = on(emptied(save), made, DAY)
        if has(save, CHARCOAL):
            out.append(day)
    return out


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    return bought(made, 500)


@pytest.mark.parametrize(("carts", "gone", "in_"), [(0, 0, 0), (1, 24, 96), (3, 72, 288)])
def test_the_first_carts_come_as_they_are_set(made: Catalogue, town: Save, carts: int, gone: int, in_: int) -> None:
    """The store has room for 150, and a week's load larger than it goes in whole while there is any room (847)."""
    assert paid(town, made, carts)[1] == (gone, in_)


def test_the_next_come_at_the_seventh_dawn(made: Catalogue, town: Save) -> None:
    assert came(setting(town, made, 1), made, 15) == [7, 14]


def test_by_the_number_set_then(made: Catalogue, town: Save) -> None:
    save = on(setting(town, made, 1), made, 2 * DAY)
    save = setting(save, made, 2)
    save = on(save, made, 4 * DAY)
    before = emptied(save)
    after = on(before, made, DAY)
    assert has(after, CHARCOAL) == 192 and has(before, MEALS) - has(after, MEALS) == 48


def test_off_and_on_again_brings_none_sooner(made: Catalogue, town: Save) -> None:
    save = on(setting(town, made, 1), made, 2 * DAY)
    save, moved = paid(setting(save, made, 0), made, 3)
    assert moved == (0, 0) and came(save, made, 6) == [5]


def test_short_of_meals_for_one_of_three(made: Catalogue) -> None:
    save, moved = paid(bought(made, 60), made, 3)
    assert moved == (48, 192) and has(save, MEALS) == 12


def test_none_while_the_pot_is_dry_and_they_come_once_it_is_not(made: Catalogue, town: Save, monkeypatch: pytest.MonkeyPatch) -> None:
    """The pot has run dry and not come round to a meal for each of forty: there are meals for one cart, and none is bought."""
    def forty(_: Town) -> int:
        return 40
    monkeypatch.setattr(pot, "mouths", forty)
    economy = town.economy
    cards = {**economy.cards, CardId("cook_pot"): CardState(stage=1)}
    stores = {**economy.stores, MEALS: put(25 * QUANTITY_SCALE, economy.time)}
    dry = replace(town, economy=replace(economy, cards=cards, stores=stores, tallies={**economy.tallies, pot.NO_MEAL: economy.time}))
    save, moved = paid(dry, made, 3)
    assert moved == (0, 0)
    stores = {**save.economy.stores, MEALS: put(500 * QUANTITY_SCALE, save.economy.time)}
    assert came(replace(save, economy=replace(save.economy, stores=stores)), made, 1) == [1]


@pytest.mark.parametrize("steps", [1, 30])
def test_a_month_away_is_the_same_in_one_step_and_in_thirty(made: Catalogue, town: Save, steps: int) -> None:
    """Five lots of three: as they are set, and at the seventh, fourteenth, twenty-first and twenty-eighth dawns."""
    save = setting(emptied(town), made, 3)
    first = save.economy.tallies["came:hers_carts"]
    for _ in range(steps):
        save = on(save, made, 30 * DAY // steps)
    assert (has(save, MEALS), save.economy.tallies["came:hers_carts"] - first) == (500 - 5 * 72, 28 * DAY)


def test_a_save_from_before_the_setting_buys_none_until_it_is_set(made: Catalogue, town: Save) -> None:
    assert CARTS not in town.story.states
    assert came(town, made, 9) == []


def rows(save: Save, made: Catalogue) -> tuple[int, int]:
    """What the card says on Stores of the meals and of the charcoal."""
    looked = save.page.looked
    seen = replace(looked, cards={**looked.cards, **card_looks(save, made, (CARD,))})
    got = {s.store: dict(s.sources) for s in view(replace(save, page=replace(save.page, looked=seen)), made).stores}
    return got[MEALS].get(CARD, 0), got[CHARCOAL].get(CARD, 0)


def test_both_causes_are_on_stores_as_the_card(made: Catalogue, town: Save) -> None:
    meals, charcoal = rows(setting(town, made, 1), made)
    assert meals < 0 < charcoal


def test_stores_says_what_the_meals_there_could_pay_for(made: Catalogue, town: Save) -> None:
    """Three set. After the first lot 500 meals pay for three again, 100 for one, and 60 for none (840)."""
    all_, one, none = (rows(setting(save, made, 3), made) for save in (town, bought(made, 100), bought(made, 60)))
    assert none == (0, 0) and one[0] < 0 and all(abs(a - 3 * b) <= 3 for a, b in zip(all_, one, strict=True))
