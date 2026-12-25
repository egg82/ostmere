"""A page left open asks again and again. The facts it leaves to the next request hold no more after many opens than after the first few, by which every place for a set of them is taken."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.settling import alike
from ashfall_app.game import api, joint
from ashfall_app.game.save import decode, encode
from tests.game.opening.test_handover import before, made


@pytest.fixture(scope="module")
def played() -> tuple[Catalogue, str]:
    """The town as the first open after the opening leaves it."""
    sheets, save = made(), before("base")
    return sheets, encode(api.visit(save, sheets, save.economy.time, False).save)


def test_many_opens_of_an_unchanged_town_leave_as_many_answers_kept(played: tuple[Catalogue, str], monkeypatch: pytest.MonkeyPatch) -> None:
    for kept in (joint._FACTS, alike._RESTED):
        monkeypatch.setattr(kept, "_last", ())
    sheets, town = played

    def answers_after(opens: int) -> int:
        for _ in range(opens):
            save = decode(town)
            api.view(api.visit(save, sheets, save.economy.time, False).save, sheets)
        live = (point[0] for _, rested in alike._RESTED._last for point in rested.at)
        return sum(len(facts._answers) for facts in (*(facts for _, facts in joint._FACTS._last), *live))

    first = answers_after(5)
    assert first > 0 and answers_after(10) == first
