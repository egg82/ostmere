"""A round or a step that a rule began runs to its end, and then the highest rule that holds has the hands (SC75)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.mixes import runs
from ashfall_app.economy.state import AmountMark, OnStore, ShareMark, TapRule
from ashfall_app.economy.stores import cap, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import SetRules
from ashfall_app.game.api import advance, view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.desk import desk
from tests.economy.small import HOUR
from tests.game.taps.test_a_step import whole as whole
from tests.game.taps.test_a_step import builds as builds
from tests.game.taps.test_a_step import FLOOR, TRACK, freed
from tests.game.taps.test_a_step import made as made
from tests.game.taps.test_a_step import town as town
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import SNARES, did, hands, on, seen


def ruled(save: Save, made: Catalogue, *cards: CardId) -> Save:
    return did(save, made, SetRules(PLAYER, tuple(TapRule(HOLDS, card) for card in cards)))


@pytest.mark.parametrize("card", (SNARES, TRACK), ids=("round", "step"))
def test_a_rule_over_a_rule_waits_for_the_end_of_what_that_began(town: Save, made: Catalogue, card: CardId) -> None:
    first = on(ruled(town, made, card), made, 60)
    assert view(first, made).days[0].running is None
    both = ruled(first, made, FLOOR, card)
    assert hands(both) == card
    assert hands(freed(both, made, 300)) == FLOOR


def test_a_rule_over_a_rule_gives_one_town_in_one_absence_or_thirty(town: Save, made: Catalogue) -> None:
    many = both = ruled(on(ruled(town, made, SNARES), made, 60), made, FLOOR, SNARES)
    lasts = HOUR + 17
    for n in range(1, 31):
        many = advance(many, made, both.economy.time + lasts * n // 30).save
    assert many.economy == on(both, made, lasts).economy


def test_the_tile_has_the_end_of_the_step_or_the_round_under_way(town: Save, made: Catalogue) -> None:
    """`ready_at` stays the stage's end. A job that no tap, entry or rule has the hands on has none, the mix's own too."""
    assert all(card.step_ends_at is None for card in view(town, made).cards)
    step, line = ruled(town, made, TRACK), ruled(town, made, SNARES)
    tile, other, round_ = seen(step, made, TRACK), seen(step, made, FLOOR), seen(line, made, SNARES)
    assert tile.step_ends_at and tile.step_ends_at == step.economy.time + (seen(town, made, TRACK).tap_takes or 0) and other.step_ends_at is None
    assert tile.ready_at and tile.ready_at > tile.step_ends_at and round_.step_ends_at == round_.ready_at is not None
    assert hands(on(step, made, tile.step_ends_at - step.economy.time - 1)) == TRACK


def test_a_round_at_a_full_store_is_said_to_end_as_the_hands_leave(town: Save, made: Catalogue) -> None:
    assert (work := made.cards[SNARES].standing)
    store = StoreId(work.makes[0][0])
    mark = OnStore(store, False, AmountMark(10 * ONE), ShareMark(10_000))
    begun = on(did(town, made, SetRules(PLAYER, (TapRule(mark, SNARES),))), made, 100)
    at = desk(begun, made, Seam()).at.town
    stores = {**begun.economy.stores, **{StoreId(s): put(cap(at, StoreId(s)) - (ONE // 5 if s == store else 0), begun.economy.time) for s, _ in work.makes}}
    near = on(replace(begun, economy=replace(begun.economy, stores=stores)), made, 1)
    tile = seen(near, made, SNARES)
    assert tile.step_ends_at and tile.progress
    left = tile.step_ends_at - near.economy.time
    assert tile.ready_at == tile.step_ends_at and left < HOUR // 2
    assert 0 <= tile.progress.whole_ms - tile.progress.done_ms - tile.progress.gain_ms * left < tile.progress.gain_ms
    assert [runs(desk(on(near, made, after), made, Seam()).at.town, PLAYER).card for after in (left - 1, left)] == [SNARES, None]
