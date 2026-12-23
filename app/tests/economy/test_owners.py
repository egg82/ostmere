"""Nothing the economy can't do goes unsaid: every count and every rate has something that does it or an item that owes it."""
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from ashfall_app.catalogue_file import load_catalogue
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.codec import dump
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import StateId
from ashfall_app.economy.owners import OWED, owing
from tests.economy.small import rate, small


def test_the_list_of_owed_rates_is_what_the_sheets_have(made: Catalogue) -> None:
    """Fewer means that an item brought some, or a sheet lost one: take the count down."""
    assert dict(owing(made)) == {what: n for what, (_, n) in OWED.items()}


def loaded(made: Catalogue, tmp_path: Path) -> Catalogue:
    (tmp_path / "it.jsonl").write_text(dump(made), encoding="utf-8")
    return load_catalogue(tmp_path / "it.jsonl")


def test_the_real_catalogue_loads(made: Catalogue, tmp_path: Path) -> None:
    assert loaded(made, tmp_path) == made


def nobody_counts(made: Catalogue) -> Catalogue:
    state = made.states[StateId("no_meal")]
    return replace(made, states={**made.states, StateId("new"): replace(state, id=StateId("new"))})


def nobody_does(made: Catalogue) -> Catalogue:
    new = rate("new", On.STORE, "fat", 1, Per.WEEK, unit="points")
    return replace(made, effects={**made.effects, new.id: new})


@pytest.mark.parametrize(("spoil", "says"), [(nobody_counts, r"nothing counts \['new'\]"), (nobody_does, r"store points \(4\)")])
def test_one_with_nobody_is_refused_as_the_game_loads_it(made: Catalogue, tmp_path: Path, spoil: Callable[[Catalogue], Catalogue],
                                                         says: str) -> None:
    with pytest.raises(ValueError, match=says):
        loaded(spoil(made), tmp_path)


def test_a_rate_on_either_path_owes_nothing() -> None:
    assert not owing(small(rate("a", On.NEED, "fat", 1), rate("b", On.STORE, "fat", 1, Per.NIGHT), rate("c", On.CAP, "fat", 9, Per.STANDING),
                           rate("d", On.NEED, "fat", 2, Per.STANDING, Do.TIMES)))
