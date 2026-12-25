"""A hurt with no known end says `hurt_open` (SC27): somebody is down by what a state says, and no record counts their days."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import EffectId, PersonId, StateId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import Hurt
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.kept import kept_words
from ashfall_app.game.work import Named
from tests.game.shown.test_view_small import begun, book, word


BOB = PersonId("bob")


@pytest.mark.parametrize(("counted", "said"), [(True, "cant_now"), (False, "hurt_open")])
def test_a_hurt_with_no_known_end_says_so(counted: bool, said: str) -> None:
    made = book()
    words: tuple[Screen, ...] = (word("state", "cant_now"), word("state", "hurt_open"))
    made = replace(made, screens=(*made.screens, *words))
    save = begun(made)
    hurts = (Hurt(BOB, EffectId("fell"), 0, 10, 10),) if counted else ()
    d = desk(replace(save, economy=replace(save.economy, hurts=hurts)), made, Seam())
    got = kept_words(d, (Refusal(Why.HURT, people=((BOB, StateId("hurt")),)),))
    assert got[Named.KEEPS, "hurt"] == d.words.own[f"state:{said}"]
