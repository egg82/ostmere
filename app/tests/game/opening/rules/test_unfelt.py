"""A card that meets a need nobody has, and can't take the hands, is told under that need's name (SC23)."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert_work import card
from ashfall_app.api.game.names import Names
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.api import view
from ashfall_app.game.work import Named
from tests.game.opening.cut_in.test_cut_in import FIRST, MEAL, NAP, SECOND, at_work, made
from tests.story import small


def untold() -> Catalogue:
    """The same, before the page tells of either need."""
    got = made()
    needs = tuple(replace(n, told=replace(n.told, opens=small.flag("never"))) for n in got.needs if n.told)
    return replace(got, needs=needs, states={**got.states, "never": small.state("never")})


@pytest.mark.parametrize(("catalogue", "of", "fullness", "energy", "unfelt"), [
    (made(), MEAL, 9, 9, "hungry"), (made(), NAP, 9, 9, "tired"), (made(), SECOND, 9, 9, None), (untold(), MEAL, 9, 9, None)],
    ids=["a meal, nobody hungry", "a nap, nobody tired", "meets no need", "a need the page has not told of"])
def test_the_card_says_which_need_is_not_there(catalogue: Catalogue, of: str, fullness: int, energy: int, unfelt: str | None) -> None:
    seen = view(at_work(catalogue, fullness=fullness, energy=energy), catalogue)
    names = {**seen.names, **{(Named.CARD, c): c for c in (FIRST, MEAL, NAP, SECOND)}}
    said = card(Names(replace(seen, names=names)), next(c for c in seen.cards if c.card == of)).blocked
    assert said is not None
    assert said.unfelt == (None if unfelt is None else seen.names[Named.FELT, unfelt])
    assert unfelt is None or said.reason is None


def test_a_need_that_somebody_has_lets_its_cure_take_the_hands() -> None:
    catalogue = made()
    seen = view(at_work(catalogue, fullness=1), catalogue)
    assert next(c.lacks for c in seen.cards if c.card == MEAL) is None
