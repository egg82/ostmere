"""A take from what is inside one place, which is a part of a store of the town's (EN21), on the real sheets."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.effects import PlaceTarget, StoreTarget
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, EffectId, PlaceId, StateId, StretchId
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of, taken_in
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story import steps
from ashfall_app.story.state import Scene, Since
from tests.economy.small import HOUR
from tests.story.conftest import made

__all__ = ["made"]
MEALS, FIRE = StoreId("meals"), BeatId("F3")
NOT_BUILT = {("dig", "game:chequer_tools"), ("older_dig", "game:chequer_tools")}
"""What a scene, an answer or a card moves in a store that nothing reads yet. It only gets shorter."""


def stocked(made: Catalogue, meals: int, carried: bool) -> Save:
    """The food is all behind one door, or half of it has been `carried` out."""
    save = new_save(made, 7, 20 * HOUR)
    card = CardId("carry_half")
    cards = {card: CardState(stage=made.cards[card].stages or 0)} if carried else {}
    story = replace(save.story, opened=save.story.opened | {StretchId("ii-5"), StretchId("ii-6")},
                    seen={**save.story.seen, BeatId("Y8"): Since(0, 0)})
    return replace(save, story=story, economy=replace(save.economy, cards={**save.economy.cards, **cards},
                                                      stores={**save.economy.stores, MEALS: put(units(meals), save.economy.time)}))


def burned(made: Catalogue, save: Save) -> tuple[Scene, Save]:
    seam, facts = Seam(), facts_of(save, made, Seam())
    known = seam.known(save.economy, made)
    told = steps.land(save.story, made, facts, made.beats[FIRE], since(save.calendar), lambda store: known.store(store, facts),
                      numbers(save, made, seam))
    told, after = taken_in(save, made, told, seam)
    return told.scenes[0], after


@pytest.mark.parametrize(("meals", "carried", "lost", "saved"), [
    (960, False, 480, "four hundred and eighty"), (960, True, 240, "two hundred and forty"), (200, False, 40, "one hundred and sixty"),
    (500, True, 125, "one hundred and twenty-five"), (200, True, 40, "sixty")])
def test_half_of_what_is_inside_goes_and_the_line_says_what_is_left_of_it(made: Catalogue, meals: int, carried: bool, lost: int,
                                                                         saved: str) -> None:
    scene, after = burned(made, stocked(made, meals, carried))
    assert after.story.states[StateId("larder_burned")] is True
    assert amount_in(after.economy, MEALS) == units(meals - lost)
    assert dict(scene.moved) == {MEALS: -units(lost)}
    [told] = [said.text for said in scene.lines if said.line.startswith("F3.11")]
    assert f", and {saved} more are out " in told


def crowded(made: Catalogue) -> Catalogue:
    """Everybody there is, in town at once: then a day's food is more than what the fire has to leave."""
    return replace(made, people={who: (Case(ALWAYS, True),) for who in made.people})


def potted(save: Save) -> Save:
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("cook_pot"): CardState(stage=1)}))


def bare(made: Catalogue, save: Save) -> object:
    return facts_of(save, made, Seam()).value((Fact.STATE, "larder_bare"))


def eaten(made: Catalogue, save: Save) -> int:
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    each = numbers(save, made, Seam())(facts)(Ref("game", ("meals_eaten_day",), "game:meals_eaten_day"))
    assert isinstance(each, Fraction) and each.denominator == 1
    return int(each)


@pytest.mark.parametrize(("carried", "share"), [(False, 1), (True, 2)])
def test_r504_a_larder_with_a_days_food_or_less_inside_is_bare(made: Catalogue, carried: bool, share: int) -> None:
    town = crowded(made)
    day = eaten(town, potted(stocked(town, 0, carried)))
    assert day > 170, "else what the fire takes decides"
    held = [potted(stocked(town, share * n, carried)) for n in (day - 1, day, day + 1)]
    assert [bare(town, save) for save in held] == [True, True, False]


@pytest.mark.parametrize("carried", [False, True])
def test_r504_a_larder_that_the_fire_would_take_fewer_than_ten_meals_from_is_bare(made: Catalogue, carried: bool) -> None:
    """It leaves 160 of all the town's."""
    held = [stocked(made, n, carried) for n in (0, 160, 169, 170, 171)]
    assert [bare(made, save) for save in held] == [True, True, True, False, False]
    assert burned(made, held[3])[0].moved == {MEALS: -units(10)}


@pytest.mark.parametrize(("meals", "said"), [(169, True), (170, False)])
def test_r504_the_fire_is_told_as_the_larder_was_when_it_began_and_stays_so(made: Catalogue, meals: int, said: bool) -> None:
    scene, after = burned(made, stocked(made, meals, False))
    told = {line.line for line in scene.lines}
    of_a_bare_one = {line.id for line in made.lines["F3"] if (Fact.STATE, "larder_bare") in line.when.reads and line.id in ("F3.1", "F3.4", "F3.5", "F3.11")}
    assert len(of_a_bare_one) == 4
    assert (of_a_bare_one <= told, bool(of_a_bare_one & told)) == (said, said)
    assert amount_in(after.economy, MEALS) == units(meals if said else 160)
    for later in (0, 900):
        held = {**after.economy.stores, MEALS: put(units(later), after.economy.time)}
        assert bare(made, replace(after, economy=replace(after.economy, stores=held))) is said


def test_everything_moved_is_in_a_store_that_the_engine_knows(made: Catalogue) -> None:
    moves = [(beat.id, move.store) for beat in made.beats.values() for move in beat.moves]
    for asked in made.questions.values():
        given = [*(m for a in (*asked.answers, *asked.changes) for m in a.gives), *(asked.left.gives if asked.left else ())]
        moves += [(asked.id, move.store) for move in given]
    moves += [(card.id, t.store) for card in made.cards.values() for pay, _ in card.pays for t in pay.reaches if isinstance(t, StoreTarget)]
    assert len(moves) > 200
    assert {(who, store) for who, store in moves if store not in made.stores} == NOT_BUILT


def test_a_share_of_some_other_place_says_nothing_of_this_one(made: Catalogue) -> None:
    here = made.effects[EffectId("ii-5/r_larder_one")]
    there = replace(here, id=EffectId("elsewhere"), when=ALWAYS, within=(PlaceTarget(PlaceId("game:face")),))
    both = replace(made, effects={**made.effects, there.id: there})
    assert burned(both, stocked(both, 960, True))[0].moved == {MEALS: -units(240)}
