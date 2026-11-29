"""A fixed notable's join (week eight's plan, item 4), on fixtures/arrivals/notable.toml merged onto the opening alone: a beat
joins a person told by line with her own split and one town card of her own on her lane only, adds one to the arrivals
tally, and the tier that reads the tally opens once she is counted. Each refusal is the fixture edited, beside the control
that loads."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, CardShare, Rules, Save, StoreId, Unlock, UnlockKind, advance, new_save, view,
)
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "arrivals" / "notable.toml"
TIER = Unlock(UnlockKind.FEATURE, "t_belonging")
BEAT = 100


def edited(tmp_path: Path, *edits: tuple[str, str]) -> Path:
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return path


@pytest.fixture(scope="module")
def opening() -> Opening:
    return load_opening(OPENING, (FIXTURE,))


@pytest.fixture(scope="module")
def rules(opening: Opening) -> Rules:
    return to_rules(opening)


def marks(s: Save, r: Rules) -> dict[str, bool | None]:
    """The town readout's mark for each lane: true keeps their own split, false is handed to a group, none is no person."""
    return {b.lane: b.own_split for b in view(s, r).lanes}


def items(s: Save, store: str) -> int:
    return next(st.segment.start_value for st in s.stores if st.store == StoreId(store)) // Q


def test_the_beat_joins_the_notable_and_the_readout_lists_her_as_keeping_her_own_split(rules: Rules):
    before, after = advance(new_save(rules), rules, BEAT - 1), advance(new_save(rules), rules, BEAT)
    assert "t_nota" not in marks(before, rules)
    assert marks(after, rules)["t_nota"] is True
    assert marks(after, rules)["t_other"] is True


def test_her_card_is_a_town_card_on_her_lane_alone(rules: Rules, opening: Opening):
    assert sorted((c.lane, c.id) for c in rules.cards if c.id.endswith("_snares")) == [("t_nota", "t_nota_snares")]
    [town] = [t for t in opening.town_cards if t.id == "{lane}_snares"]
    assert town.lanes == ["t_nota"]
    s = advance(new_save(rules), rules, BEAT)
    assert Unlock(UnlockKind.CARD, "t_nota_snares") in s.unlocked and Unlock(UnlockKind.CARD, "t_other_work") in s.unlocked


def test_her_own_split_runs_her_card_alone_in_the_town_mix_taking_one_store_for_two(rules: Rules):
    s = advance(new_save(rules), rules, BEAT)
    [mix] = s.mixes
    assert {c.card: c.share_bp for c in mix.components if isinstance(c, CardShare) and c.card.endswith("_snares")} == {"t_nota_snares": 10000}
    done = advance(s, rules, BEAT + 2 * 2400)
    assert (items(s, "t_cord") - items(done, "t_cord"), items(done, "t_catch") - items(s, "t_catch")) == (2, 4)


def test_the_join_adds_exactly_one_to_the_tally_and_the_tier_opens_only_once_she_is_counted(rules: Rules):
    early, late = advance(new_save(rules), rules, BEAT - 1), advance(new_save(rules), rules, BEAT)
    assert (items(early, "t_arrivals"), items(late, "t_arrivals")) == (1, 2)
    assert TIER not in early.unlocked and TIER in late.unlocked


@pytest.mark.parametrize(("name", "message", "edits"), [
    ("two counted for one join", "joins 1 not yet counted but adds 2",
     (('stores = [{ store = "t_arrivals", items = 1 }], unlocks = [{ unlock_kind = "card", id = "t_nota_snares" }]',
       'stores = [{ store = "t_arrivals", items = 2 }], unlocks = [{ unlock_kind = "card", id = "t_nota_snares" }]'),)),
    ("none counted for one join", "joins 1 not yet counted but adds 0",
     (('stores = [{ store = "t_arrivals", items = 1 }], unlocks = [{ unlock_kind = "card", id = "t_nota_snares" }]',
       'unlocks = [{ unlock_kind = "card", id = "t_nota_snares" }]'),)),
    ("a line person joined with no story line", "joined t_nota, a line person, and writes no story line",
     (('line_keys = ["t_l_beat"], ', ''),)),
    ("a line person with no person subject", "joined t_nota, a line person, and no person subject feeds from it",
     (('[[subjects]]\nid = "t_s_nota_came"\nkind = "person"\nsource = { source_kind = "lane", id = "t_nota", way = "joined" }\n'
       'first = { keys = ["t_j_nota"] }\ncatchup = { keys = ["t_j_nota"] }\n', ''),)),
    ("a tier that needs more arrivals than the joins supply", "supplies 2 items, progress needs 3",
     (('id = "t_arrivals", value = 2 }', 'id = "t_arrivals", value = 3 }'),)),
    ("a join without her own split and no group", "joins t_nota without its own split, and the lane has no group",
     (('card = "t_nota_snares", own_split = true', 'card = "t_nota_snares", own_split = false'),)),
])
def test_the_loader_refuses(tmp_path: Path, name: str, message: str, edits: tuple[tuple[str, str], ...]):
    with pytest.raises(ValueError, match=message):
        load_opening(OPENING, (edited(tmp_path, *edits),))
