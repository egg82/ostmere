"""The memo the snapshot of a copied tree reads (tests/weektwo/keying/snapshot.py) gives the ids of the rules a day's state
builds, the same as building them, and a state past a changed file is built again."""
import tomllib
from pathlib import Path

import pytest

from ashfall_app.rules.schema import DAYS, OPENING, Opening
from tests import memo
from tests.weektwo.keying import shape, snapshot
from tests.weektwo.saves.test_chapter_added import ADDED_TOML

PREFIX = 3
"""How many days the walks here cover: the rules are built per day, and the first few are the cheap ones."""


@pytest.fixture
def days(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Opening, list[Path]]:
    monkeypatch.setenv(memo.MEMO_ENV, str(tmp_path / "memo"))
    extra = tmp_path / "day_zz.toml"
    extra.write_text(ADDED_TOML)
    return Opening.model_validate(tomllib.loads(OPENING.read_text())), [*DAYS[:PREFIX], extra]


def test_a_remembered_state_has_the_ids_of_the_rules_it_built_and_the_day_past_a_change_is_built(days: tuple[Opening, list[Path]]):
    opening, files = days
    real = shape.rules_through(opening, files)
    with snapshot.remembering():
        built = shape.rules_through(opening, files)
        remembered = shape.rules_through(opening, files[:PREFIX] + [files[-1]])
        again = shape.rules_through(opening, files)
    assert [shape.ids(r) for r in built] == [shape.ids(r) for r in real]
    assert [shape.ids(r) for r in again] == [shape.ids(r) for r in real]
    assert [type(r).__name__ for r in again] == ["Remembered"] * PREFIX + ["Rules"], "only the last is built again"
    assert [shape.ids(r) for r in remembered[:PREFIX]] == [shape.ids(r) for r in real[:PREFIX]]
    assert "zz_clock" not in str(shape.ids(again[PREFIX - 1])) and "zz_clock" in str(shape.ids(again[PREFIX]))


def test_a_day_file_changed_under_its_name_is_not_served_from_the_memo(days: tuple[Opening, list[Path]], tmp_path: Path):
    opening, files = days
    after = DAYS[PREFIX]
    renamed = tmp_path / "again" / files[-1].name
    renamed.parent.mkdir()
    renamed.write_text(files[-1].read_text().replace("zz_clock", "zz_clock_two"))
    with snapshot.remembering():
        shape.rules_through(opening, [*files, after])
        again = shape.rules_through(opening, [*files[:-1], renamed, after])
    assert [type(r).__name__ for r in again] == ["Remembered", "Remembered", "Remembered", "Rules", "Rules"]
    assert "'zz_clock_two'" in str(shape.ids(again[PREFIX])) and "'zz_clock'" not in str(shape.ids(again[PREFIX]))
