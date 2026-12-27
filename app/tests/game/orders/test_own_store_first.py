"""Somebody whose own job lacks one store makes that store first (format.md, "Crews"), on the real sheets."""
import re
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.state import CardShare, Day
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, MixId, OfferId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix
from ashfall_app.game.api import act, advance, new_save, view
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from ashfall_app.game.show.desk import desk
from ashfall_app.story.state import Asked, Since
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
MARTIN, MARY = PersonId("martin"), PersonId("mary")
BAY, LYE, CUT, POLES = CardId("bay"), CardId("make_lye"), CardId("cut_poles"), StoreId("poles")
MIX = MixId("m")


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    """He has his bay by the gap, and the store has no poles."""
    save = past_opening(new_save(made, 1, 20 * HOUR), made)
    states = {**save.story.states, "o_stay": "bay", "martin_sleeps": "bay", "martin_is": "town"}
    seen = {**save.story.seen, "K1": Since(0, 0), "K5": Since(0, 0)}
    return settled(replace(save, story=replace(save.story, states=states, seen=seen)), made, Seam())


def holding(save: Save, made: Catalogue, poles: int) -> Save:
    stores = {**save.economy.stores, POLES: put(poles * QUANTITY_SCALE, save.economy.time)}
    return settled(replace(save, economy=replace(save.economy, stores=stores)), made, Seam())


def hands_of(save: Save, made: Catalogue, who: PersonId) -> Mapping[CardId, Fraction]:
    """What `who` does first."""
    at = desk(save, made, Seam()).at.town
    return next((w.plans[0] for w in hands_now(at) if w.plans and who in (p for p, _ in w.people)), dict[CardId, Fraction]())


def built(save: Save, card: CardId = BAY) -> bool:
    return card in save.economy.cards and save.economy.cards[card].stage == 1


def done_after(save: Save, made: Catalogue) -> int:
    """Whole hours until the bay stands."""
    for hour in range(1, 24):
        save = advance(save, made, hour * HOUR).save
        if built(save):
            return hour
    raise AssertionError("no bay in a day")


def did(save: Save, made: Catalogue, *actions: Action) -> Save:
    for action in actions:
        got = act(save, made, save.economy.time, action, save.actions)
        assert not isinstance(got, Refusal), got
        save = got.save
    return save


def test_from_no_poles_he_cuts_them_all_his_time_and_the_bay_is_done_in_about_eight_hours(town: Save, made: Catalogue) -> None:
    assert hands_of(town, made, MARTIN) == {CUT: 1}
    assert done_after(town, made) in (7, 8)


def test_a_mix_that_the_player_set_is_left_alone(town: Save, made: Catalogue) -> None:
    other = next(c for c in hands_of(holding(town, made, 24), made, PersonId("lucy")) if c != CUT)
    mine = did(town, made, SaveMix(MIX, (CardShare(other, 10_000),), "m"), RunMix(MARTIN, MIX))
    assert hands_of(mine, made, MARTIN) == {other: 1}
    given = replace(mine, economy=replace(mine.economy, days={**mine.economy.days, MARTIN: Day(MIX, given=True)}))
    assert hands_of(given, made, MARTIN) == {CUT: 1}


def test_with_nothing_in_the_town_that_makes_the_store_he_works_as_before(town: Save, made: Catalogue) -> None:
    unmade = replace(made, cards={**made.cards, BAY: _takes(made.cards[BAY], StoreId("nothing_makes_it"))})
    assert hands_of(town, unmade, MARTIN) == hands_of(holding(town, made, 24), unmade, MARTIN) != {CUT: 1}


def _takes(card: Card, store: StoreId) -> Card:
    return replace(card, inputs=(Case(ALWAYS, {store: Fraction(24)}),))


def test_for_a_job_that_comes_round_again_he_works_as_before(town: Save, made: Catalogue) -> None:
    round_again = replace(made, cards={**made.cards, BAY: replace(made.cards[BAY], stages=None)})
    assert hands_of(town, round_again, MARTIN) != {CUT: 1}


def test_two_who_want_the_same_store_both_make_it(town: Save, made: Catalogue) -> None:
    lye, bay = made.cards[LYE], made.cards[BAY]
    assert isinstance(lye.doer, ByParty) and isinstance(bay.doer, ByParty)
    goes = replace(lye.doer, if_empty=(MARY,), waits=bay.doer.waits)   # by herself, as he does: on the sheets it waits for a tap
    both = replace(made, cards={**made.cards, LYE: replace(_takes(lye, POLES), doer=goes, when=bay.when)})
    opened = town.story.opened | {s.id for s in made.stretches[:4]}
    story = replace(town.story, opened=opened, states={**town.story.states, "mary_is": "town"})
    at = settled(replace(town, story=story), both, Seam())
    assert hands_of(at, both, MARTIN) == hands_of(at, both, MARY) == {CUT: 1}
    later = advance(at, both, 12 * HOUR).save
    assert built(later) and built(later, LYE)


def test_poles_that_come_in_from_elsewhere_start_the_bay_and_he_stops_cutting(town: Save, made: Catalogue) -> None:
    some = advance(town, made, HOUR // 2).save
    full = advance(holding(some, made, 24), made, HOUR).save
    assert full.economy.cards[BAY].trip is not None
    assert hands_of(full, made, MARTIN) == {BAY: 1}


def test_a_night_away_builds_it_and_comes_to_the_same_as_two_looks(town: Save, made: Catalogue) -> None:
    morning = advance(town, made, 8 * HOUR).save
    assert built(morning) and hands_of(morning, made, MARTIN) != {CUT: 1}
    assert encode(advance(morning, made, 12 * HOUR).save) == encode(advance(town, made, 12 * HOUR).save)


@pytest.mark.parametrize(("poles", "hours"), [(0, "8"), (12, "7"), (13, "7"), (24, "6")])
def test_the_answers_hours_are_the_bay_and_the_poles_that_the_store_lacks(town: Save, made: Catalogue, poles: int, hours: str) -> None:
    asked = replace(town.story, asked={**town.story.asked, OfferId("o_stay"): Asked(Since(0, 0))},
                    states={k: v for k, v in town.story.states.items() if k not in ("o_stay", "martin_sleeps")})
    shown = view(holding(replace(town, story=asked), made, poles), made)
    assert set(re.findall(r"about (\S+) hours", str(shown.questions))) == {hours}
