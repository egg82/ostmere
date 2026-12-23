"""A take from what is inside one place, which is a part of a store of the town's (EN21), on the real sheets."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PlaceTarget, StoreTarget
from ashfall_app.design.ids import BeatId, EffectId, PlaceId, StateId, StretchId
from ashfall_app.economy.limits.inside import PARTS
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
NOT_BUILT = {("B35", "game:wraps"), ("dig", "game:chequer_tools"), ("older_dig", "game:chequer_tools")}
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
    (960, False, 480, "Four hundred and eighty"), (960, True, 240, "Two hundred and forty"), (200, False, 40, "One hundred and sixty"),
    (150, False, 0, "One hundred and fifty"), (500, True, 90, "One hundred and sixty")])
def test_half_of_what_is_inside_goes_and_the_line_says_what_is_left_of_it(made: Catalogue, meals: int, carried: bool, lost: int,
                                                                         saved: str) -> None:
    scene, after = burned(made, stocked(made, meals, carried))
    assert after.story.states[StateId("larder_burned")] is True
    assert amount_in(after.economy, MEALS) == units(meals - lost)
    assert dict(scene.moved) == {MEALS: -units(lost)}
    [told] = [said.text for said in scene.lines if said.line.startswith("F3.11")]
    assert f" {saved} meals " in told


def test_everything_moved_is_in_a_store_that_the_engine_knows(made: Catalogue) -> None:
    moves = [(beat.id, move.store) for beat in made.beats.values() for move in beat.moves]
    for asked in made.questions.values():
        given = [*(m for a in (*asked.answers, *asked.changes) for m in a.gives), *(asked.left.gives if asked.left else ())]
        moves += [(asked.id, move.store) for move in given]
    moves += [(card.id, t.store) for card in made.cards.values() for pay, _ in card.pays for t in pay.reaches if isinstance(t, StoreTarget)]
    assert len(moves) > 200
    assert {(who, store) for who, store in moves if store not in made.stores and store not in PARTS} == NOT_BUILT


def test_a_share_of_some_other_place_says_nothing_of_this_one(made: Catalogue) -> None:
    here = made.effects[EffectId("ii-5/r_larder_one")]
    there = replace(here, id=EffectId("elsewhere"), when=ALWAYS, within=(PlaceTarget(PlaceId("game:face")),))
    both = replace(made, effects={**made.effects, there.id: there})
    assert burned(both, stocked(both, 960, True))[0].moved == {MEALS: -units(240)}
