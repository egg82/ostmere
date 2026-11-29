"""The town's stamp list and a stamp change's cold flag (api/contract/town/map.txt, "MAP", acceptance 11 and 12), on
fixtures/town/places.toml with a town_stamps table appended. Each refusal is the fixture edited, beside the control that loads."""
from pathlib import Path

import pytest

from ashfall_app.api.models import Unlock, UnlockKind
from ashfall_app.api.world.map_models import Stamp, StampChange
from ashfall_app.rules.schema import OPENING, load_opening
from tests.rules.loaders.test_places import FIXTURE, RIDGE_STAMPS, TEXT, game_of, later

BRIDGE = '{ unlock_kind = "feature", id = "m_bridge" }'
ROW = f'\n[[town_stamps]]\nkind = "abbey"\nafter = {BRIDGE}\n'
NEVER = '\n[[features]]\nid = "m_never"\n'


def with_town(tmp_path: Path, rows: str = ROW) -> Path:
    path = tmp_path / FIXTURE.name
    path.write_text(TEXT + rows)
    return path


def test_a_fixture_with_no_town_stamps_serves_none():
    assert game_of(FIXTURE).content().town_stamps == []


def test_the_town_stamps_are_served_in_order_across_two_chapters(tmp_path: Path):
    second = later(tmp_path, '[[town_stamps]]\nkind = "city"\ncold = true\nafter = { unlock_kind = "feature", id = "m_far" }\n')
    served = game_of(with_town(tmp_path), second).content().town_stamps
    assert served == [StampChange(kind=Stamp.ABBEY, after=Unlock(category=UnlockKind.FEATURE, id="m_bridge"), cold=False),
                      StampChange(kind=Stamp.CITY, after=Unlock(category=UnlockKind.FEATURE, id="m_far"), cold=True)]


TOWN_PLANTS = {
    "a kind outside the set": (ROW.replace("abbey", "volcano"), "town_stamps"),
    "an after of kind offer": (ROW.replace('"feature"', '"offer"'), "the town"),
    "an after of an unknown feature": (ROW.replace("m_bridge", "m_nowhere"), "the town"),
    "an after nothing unlocks": (ROW.replace("m_bridge", "m_never") + NEVER, "the town"),
}


@pytest.mark.parametrize("plant", TOWN_PLANTS)
def test_each_bad_town_stamp_fails_the_load_naming_the_town(tmp_path: Path, plant: str):
    rows, named = TOWN_PLANTS[plant]
    with pytest.raises(ValueError) as e:
        load_opening(OPENING, (with_town(tmp_path, rows),))
    assert named in str(e.value), str(e.value)


def test_a_cold_flag_is_served_as_given_and_false_when_absent(tmp_path: Path):
    cold = RIDGE_STAMPS.replace(" } }]", " }, cold = true }]")
    assert cold != RIDGE_STAMPS
    path = tmp_path / "cold.toml"
    path.write_text(TEXT.replace(RIDGE_STAMPS, cold) + ROW.replace('after =', 'cold = true\nafter ='))
    game = game_of(path).content()
    ridge = next(p for p in game.places if p.place == "m_ridge")
    assert [c.cold for c in ridge.stamps] == [True] and [c.cold for c in game.town_stamps] == [True]
    assert [c.cold for p in game_of(FIXTURE).content().places for c in p.stamps] == [False]
