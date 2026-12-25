"""The shut face says why (`face_fell`, EN126)."""
import math

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cards import chosen
from ashfall_app.design.ids import StateId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.story.lines import versions
from tests.economy.small import Played, begun, counted, went
from tests.economy.test_dusk import FOG, NIGHT_FACE, dark, fogged, needs, next_dawn

FACE_LINE = "card_oil_store_out.face"


def said(loop: Played) -> set[str]:
    """What the oil store's card says of the oil having run short."""
    lines = versions(loop.plan.catalogue, "card:oil_store", loop.now().town.facts)
    return {line.id for line in lines if line.id.startswith("card_oil_store_out")}


def player_sets(loop: Played, face: str) -> Played:
    economy = chosen(loop.economy, CardId("oil_store"), StateId("night_face"))
    return begun(economy, loop.plan.catalogue, {**loop.given, NIGHT_FACE: face})


@pytest.mark.parametrize("face", ["open", "shut"])
def test_a_face_that_fell_is_told_until_the_player_sets_it(made: Catalogue, face: str) -> None:
    loop = fogged(made, math.ceil(needs(made)[1]))
    assert not counted(loop, "face_fell") and said(loop) == set()
    loop = went(loop, 12)
    assert counted(loop, "face_fell") and said(loop) == {FACE_LINE} and dark(loop) == set()
    loop = went(player_sets(went(loop, 6), face), 0)
    assert not counted(loop, "face_fell") and said(loop) == set() and loop.given[NIGHT_FACE] == face


def test_a_face_opened_again_falls_again_at_the_next_short_dusk(made: Catalogue) -> None:
    loop = went(player_sets(went(fogged(made, math.ceil(needs(made)[1])), 18), "open"), 0)
    assert not counted(loop, "face_fell")
    loop = went(next_dawn(went(loop, 6)), 12)
    assert counted(loop, "face_fell") and loop.given[NIGHT_FACE] == "shut"


def test_a_face_the_player_shut_did_not_fall(made: Catalogue) -> None:
    loop = went(fogged(made, math.ceil(needs(made)[1]), {**FOG, NIGHT_FACE: "shut"}), 12)
    assert not counted(loop, "face_fell") and said(loop) == set()


def test_with_the_oil_out_the_card_says_that_instead(made: Catalogue) -> None:
    loop = went(fogged(made, 0), 12)
    assert counted(loop, "face_fell") and said(loop) == {"card_oil_store_out.dark"}
