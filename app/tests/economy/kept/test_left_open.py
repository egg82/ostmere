"""A page left open asks again and again. The facts it leaves to the next request hold no more after many opens than after the first few, by which every place for a set of them is taken."""
from typing import Any, cast

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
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
    facts_kept: Any = vars(joint)["_FACTS"]
    rested_kept: Any = vars(alike)["_RESTED"]
    for kept in (facts_kept, rested_kept):
        monkeypatch.setattr(kept, "_last", ())
    sheets, town = played

    def answers_after(opens: int) -> int:
        for _ in range(opens):
            save = decode(town)
            api.view(api.visit(save, sheets, save.economy.time, False).save, sheets)
        facts = cast("tuple[tuple[object, KeptFacts], ...]", vars(facts_kept)["_last"])
        rested = cast("tuple[tuple[object, alike.Rested], ...]", vars(rested_kept)["_last"])
        every = [kept for _, kept in facts] + [live for _, loop in rested for live, _ in loop.at]
        return sum(len(vars(kept)["_answers"]) for kept in every)

    first = answers_after(5)
    assert first > 0 and answers_after(10) == first
