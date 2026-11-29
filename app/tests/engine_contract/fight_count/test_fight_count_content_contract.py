"""The content check on a fighting trip's town twin (engine/design/combat/fights.txt, "A fighting trip's count": "its completion adds
the same one unit, held by the content check that a card and its twin add the same to a count"), on fight_count.toml merged
onto the opening alone: the twin adds exactly what the fighting card's count adds, on the same store. Written blind from that
part and the existing twin checks' tests."""
from pathlib import Path

import pytest

from ashfall_app.engine import CardId, StoreId
from fight_count_world import kills
from ashfall_app.rules.checks.people.player_checks import check_player_only
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parent / "fight_count.toml"
TEXT = FIXTURE.read_text()
TWIN_ADDS = 'outcome = { stores = [{ store = "t_trips", items = 1 }] }\n'
DIFFERS = "adds to a tally store differently from its twin_of t_trip"


def load(tmp_path: Path, old: str = "", new: str = "") -> Opening:
    text = TEXT
    if old:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    o = load_opening(OPENING, (path,))
    check_player_only(o)
    return o


@kills(4)
def test_the_fixture_loads_with_the_trip_naming_the_count_and_its_twin_adding_one(tmp_path: Path):
    o = load(tmp_path)
    trip = next(c.fight for c in to_rules(o).cards if c.id == CardId("t_trip"))
    assert trip is not None and trip.fought == StoreId("t_trips")
    assert any(c.id == "t_scout_trip" and c.twin_of == "t_trip" for c in o.cards)


@kills(2, 13)
@pytest.mark.parametrize(("what", "new"), [
    pytest.param("two units", TWIN_ADDS.replace("items = 1", "items = 2"), marks=kills(2)),
    pytest.param("nothing", "", marks=kills(2)),
    pytest.param("one unit on another store", TWIN_ADDS.replace('"t_trips"', '"t_other"'), marks=kills(13)),
], ids=lambda v: v if isinstance(v, str) and len(v) < 30 else None)
def test_a_twin_adding_anything_but_one_unit_to_the_same_count_fails(tmp_path: Path, what: str, new: str):
    with pytest.raises(ValueError, match=DIFFERS):
        load(tmp_path, TWIN_ADDS, new)
