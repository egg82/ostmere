"""The opening compiles as the stretch before i-1."""
import pytest
from tests.design.opening.opening_sheets import OPENING, rows, with_the_opening

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.checks import problems
from ashfall_app.design.conditions import Fact
from ashfall_app.economy.measures import check

type Found = tuple[Catalogue, tuple[str, ...]]
"""What compiled, and the faults of compiling."""


@pytest.fixture(scope="session")
def opened() -> Found:
    return compile_found(with_the_opening())


@pytest.fixture(scope="session")
def wrong(opened: Found) -> tuple[str, ...]:
    """What the checks that follow find. Timed apart from the compiling."""
    return problems(opened[0], {})


def test_it_compiles_with_no_fault(opened: Found, wrong: tuple[str, ...]) -> None:
    assert (opened[1], wrong) == ((), ())


def test_it_is_the_first_stretch_and_the_next_opens_as_it_ends(opened: Found) -> None:
    first, second = opened[0].stretches[:2]
    assert (first.id, second.id) == ("i-0", "i-1")
    assert second.opens == first.ends


def test_every_record_is_in_the_catalogue(opened: Found) -> None:
    made = opened[0]
    for kind, got in (("play", made.cards), ("beats", made.beats), ("states", made.states), ("lines", made.line_ids)):
        ids = [r["id"] for r in rows(kind)]
        assert ids and not [i for i in ids if i not in got], kind


def test_every_state_with_a_level_is_one_the_game_sets(opened: Found) -> None:
    levels = [r["state"] for r in rows("thresholds")]
    assert levels == list(dict.fromkeys(levels))
    assert set(levels) == {r["id"] for r in rows("states") if r.get("odd")} == set(opened[0].levels)
    check(opened[0])
    read = {name for b in opened[0].beats.values() if b.stretch == "i-0" for fact, name in b.when.reads if fact is Fact.STATE}
    assert read & set(levels)


def test_every_scene_comes_at_its_instant() -> None:
    assert not [r["id"] for r in rows("beats") if r["lands"] != "now" or "at_once" in r or "repeats" in r]


def test_the_game_does_not_read_the_folder_yet() -> None:
    assert not (OPENING.parent / "sheets" / "i-0").exists()


def test_what_fills_a_need_is_a_rate_or_a_card_of_the_catalogue(opened: Found) -> None:
    fills = [need.fill for need in opened[0].needs if need.fill]
    assert [bool(f.rate) for f in fills] == [True, False]
    assert all(f.rate in opened[0].effects if f.rate else f.card in opened[0].cards for f in fills)
