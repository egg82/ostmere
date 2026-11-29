"""A region opened by a beat with a fighting trip (week-six-plan item 4), on fixtures/fights/trips/fighting_trip.toml merged onto
the opening alone: the trip keeps its count as its fight's `fought`, its town twin does not fight and adds the same
one, and the finite checks read the count as made by an uncapped maker. Each refusal is the fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.engine import QUANTITY_SCALE as Q, CardId, InvalidRulesError, StoreId
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "fights" / "trips" / "fighting_trip.toml"
TWIN_ADDS = 'outcome = { stores = [{ store = "t3_ore", items = 2 }, { store = "t3_trips", items = 1 }] }'
DIG_MAKES = 'work_s = 7200\noutcome = { stores = [{ store = "t3_ore", items = 1 }] }'


def edited(tmp_path: Path, *edits: tuple[str, str]) -> Path:
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return path


def load_with(path: Path) -> Opening:
    return load_opening(OPENING, (path,))


def test_the_trip_counts_on_its_fight_and_its_twin_adds_the_same_one() -> None:
    r = to_rules(load_with(FIXTURE))
    cards = {c.id: c for c in r.cards}
    walk = cards[CardId("t3_walk")]
    assert walk.fight is not None and walk.fight.fought == StoreId("t3_trips")
    assert StoreId("t3_trips") not in {a.store for a in walk.outcome.stores}, "the count is the fight's, not the won share's"
    for twin in ("t3_helper_t3_walk",):
        assert cards[CardId(twin)].fight is None
        assert [a.quantity for a in cards[CardId(twin)].outcome.stores if a.store == StoreId("t3_trips")] == [Q]


@pytest.mark.parametrize("edit,message", [
    ((TWIN_ADDS, TWIN_ADDS.replace('"t3_trips", items = 1', '"t3_trips", items = 2')),
     "card t3_helper_t3_walk: adds to a tally store differently from its twin_of t3_walk"),
    ((TWIN_ADDS, 'outcome = { stores = [{ store = "t3_ore", items = 2 }] }'),
     "card t3_helper_t3_walk: adds to a tally store differently from its twin_of t3_walk"),
    ((DIG_MAKES, DIG_MAKES.replace('items = 1 }]', 'items = 1 }, { store = "t3_trips", items = 1 }]')),
     "card t3_helper_t3_dig: adds to t3_trips, the count of t3_walk's fight, but is not t3_walk's town twin"),
    (('outcome = { unlocks = [] }', 'outcome = { stores = [{ store = "t3_trips", items = 1 }] }'),
     "t3_walk: tally store t3_trips is made by an outcome"),
])
def test_a_count_made_by_anything_but_the_trip_and_its_twins_is_refused(
        tmp_path: Path, edit: tuple[str, str], message: str) -> None:
    with pytest.raises((ValueError, InvalidRulesError), match=message):
        to_rules(load_with(edited(tmp_path, edit)))


def test_a_count_whose_trip_draws_a_finite_pool_is_flagged(tmp_path: Path) -> None:
    """The control for the finite checks: the count is made by an uncapped maker only while the trip's input is; drawn
    from a pool nothing refills, the finds' gate on five walks can be soft-locked."""
    pool = ('[[stores]]\nid = "t3_ore"', '[[stores]]\nid = "t3_pool"\nlabel_key = "t3_s_ore"\ncap_items = 4\n\n'
            '[[stores]]\nid = "t3_ore"')
    walk_in = ('xp_per_hour = 360\ninputs = [{ store = "t3_post", items = 2 }]\noutcome = { stores = [{ store = "t3_ore", items = 2 }] }\nfight',
               'xp_per_hour = 360\ninputs = [{ store = "t3_pool", items = 2 }]\noutcome = { stores = [{ store = "t3_ore", items = 2 }] }\nfight')
    twin_in = ('work_s = 28800\ninputs = [{ store = "t3_post", items = 2 }]', 'work_s = 28800\ninputs = [{ store = "t3_pool", items = 2 }]')
    with pytest.raises(ValueError, match="store t3_pool: finite"):
        load_with(edited(tmp_path, pool, walk_in, twin_in))
