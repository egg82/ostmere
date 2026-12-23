"""A party that goes by itself counts whoever it doesn't name (SC27, SC52, answer 552): everybody who really leaves."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from tests.game.shown.leaks import leaks
from tests.game.shown.test_view_small import begun, book
from tests.story import small

WALK = CardId("walk")
BOB, CAT, DAN, EVE = (PersonId(p) for p in ("bob", "cat", "dan", "eve"))


def going(people: tuple[PersonId, ...], along: tuple[PersonId, ...] = ()) -> Catalogue:
    """The walk goes by itself with `people`, and `along` go with them."""
    made = book()
    walk = made.cards[WALK]
    assert isinstance(walk.doer, ByParty)
    doer = replace(walk.doer, slots=(Case(ALWAYS, len(people)),), come=people, if_empty=people, waits=small.flag("met"),
                   along=tuple(Member(PersonTarget(p), ALWAYS) for p in along))
    return replace(made, cards={**made.cards, WALK: replace(walk, doer=doer)},
                   people={**made.people, **{p: (Case(ALWAYS, True),) for p in (*people, *along)}})


@pytest.mark.parametrize(("people", "along", "met", "unnamed"), [
    ((BOB, CAT, DAN), (), (BOB, CAT, DAN), 0),
    ((BOB, CAT, DAN, EVE), (), (BOB, CAT), 2),
    ((BOB, CAT, DAN), (), (BOB, CAT), 1),
    ((BOB, CAT, DAN), (), (), 3),
    ((BOB,), (), (), 1),
    ((BOB, CAT), (DAN,), (BOB,), 2),
], ids=["all_named", "two_more", "one_more", "none_named", "none_named_one", "somebody_along"])
def test_everybody_who_leaves_is_named_or_counted(people: tuple[PersonId, ...], along: tuple[PersonId, ...], met: tuple[PersonId, ...], unnamed: int):
    made = going(people, along)
    save = begun(made)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset(met))))
    got = view(save, made)
    [card] = [c for c in got.cards if c.card == WALK]
    assert card.if_empty is not None and card.if_empty.people == tuple(p for p in people if p in met)
    assert card.if_empty.unnamed == unnamed
    assert leaks(got, save, made) == []
    [wire] = [c.if_empty for c in wire_view(got).cards if c.card == WALK]
    assert wire is not None and wire.unnamed == unnamed
