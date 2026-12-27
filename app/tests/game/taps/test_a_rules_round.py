"""A round or a step that a rule began runs to its end, and then the highest rule that holds has the hands (SC75)."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import TapRule
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import SetRules
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.taps.test_a_step import FLOOR, TRACK, freed
from tests.game.taps.test_a_step import builds as builds
from tests.game.taps.test_a_step import made as made
from tests.game.taps.test_a_step import town as town
from tests.game.taps.test_a_step import whole as whole
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import MIX, SNARES, did, hands, on, seen


def ruled(save: Save, made: Catalogue, *cards: CardId) -> Save:
    return did(save, made, SetRules(PLAYER, tuple(TapRule(HOLDS, card) for card in cards)))


@pytest.mark.parametrize("card", (SNARES, TRACK), ids=("round", "step"))
def test_a_rule_over_a_rule_waits_for_the_end_of_what_that_began(town: Save, made: Catalogue, card: CardId) -> None:
    first = on(ruled(town, made, card), made, 60)
    assert view(first, made).days[0].running is None
    both = ruled(first, made, FLOOR, card)
    assert hands(both) == card
    assert hands(freed(both, made, 300)) == FLOOR


def test_a_rule_takes_over_from_the_mix_at_once(town: Save, made: Catalogue) -> None:
    day = view(ruled(town, made, SNARES), made).days[0]
    assert view(town, made).days[0].running == MIX and day.running is None and day.on == 0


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
