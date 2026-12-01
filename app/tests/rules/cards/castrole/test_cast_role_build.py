"""A cast role's building cards and a one-off that shortens a build (week-eight-plan item 11), on fixtures/scribe/scribe.toml
merged onto the opening alone, read through the engine's view: a hands card and a town twin on the cast lane only, listing
its three candidate lanes, with a fourth person the role never reaches; a staged hands build `only_player = "story"`; a
one-off whose completion keeps a lasting sourced entry on the build's work. The plants are the fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    CardId, CardView, Rules, Save, TapCard, UnlockKind, advance, decide, explain_work, new_save, view,
)
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "scribe" / "scribe.toml"
CANDIDATES = ("t_a", "t_b", "t_c")
TWINS = tuple(f"{lane}_t_read" for lane in CANDIDATES)
AFTER_CAST = 2000
"""The cast lands at 1000 s; nothing is due between."""
JOIN = 'id = "t_join_{}"\nwhen = {{ test = "after_time", value = 0 }}'
WAY_S, MARK_S = 1000, 600


def rules_of(tmp_path: Path, *edits: tuple[str, str]) -> Rules:
    """The fixture with each (old, new) replaced, old unique, loaded with every check and built."""
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    o = load_opening(OPENING, (path,))
    check_opening(o)
    return build_rules(o)


def only_joining(*lanes: str) -> tuple[tuple[str, str], ...]:
    """Edits holding every person but `lanes` back until after the cast, so the cast has only those to give the role."""
    return tuple((JOIN.format(x), JOIN.format(x).replace("value = 0", "value = 5000")) for x in (*CANDIDATES, "t_d") if x not in lanes)


def cards(s: Save, r: Rules) -> dict[str, CardView]:
    return {c.card: c for c in view(s, r).cards}


def features(s: Save, r: Rules) -> set[str]:
    return {u.id for u in view(s, r).unlocked if u.kind == UnlockKind.FEATURE}


def open_twins(s: Save, r: Rules) -> list[str]:
    return [c for c in TWINS if c in cards(s, r) and cards(s, r)[c].blocker is None]


@pytest.mark.parametrize("lane", CANDIDATES)
def test_the_twin_is_open_on_the_cast_lane_alone_whoever_of_the_three_is_cast(tmp_path: Path, lane: str):
    r = rules_of(tmp_path, *only_joining(lane, "t_d"))
    assert open_twins(advance(new_save(r), r, 500), r) == [], "no lane has it before the cast"
    s = advance(new_save(r), r, AFTER_CAST)
    assert {f for f in features(s, r) if f.startswith("t_scribe_")} == {f"t_scribe_{lane}"}
    assert open_twins(s, r) == [f"{lane}_t_read"]
    assert cards(s, r)["t_read"].blocker is None, "the hands' card is no lane's"


def test_a_person_with_no_card_of_the_roles_is_never_cast_and_has_no_twin(tmp_path: Path):
    r = rules_of(tmp_path, *only_joining("t_d"))
    s = advance(new_save(r), r, AFTER_CAST)
    assert not {f for f in features(s, r) if f.startswith("t_scribe_")}
    assert open_twins(s, r) == [] and "t_d_t_read" not in cards(s, r) and "t_d_work" in cards(s, r)


def test_a_fourth_lane_in_the_twins_list_is_refused_since_the_role_has_no_feature_for_it(tmp_path: Path):
    with pytest.raises(ValueError, match="t_scribe_t_d"):
        rules_of(tmp_path, ('lanes = ["t_a", "t_b", "t_c"]\nkinds', 'lanes = ["t_a", "t_b", "t_c", "t_d"]\nkinds'))


def test_a_require_naming_a_fixed_lanes_feature_leaves_the_cast_lane_without_its_twin(tmp_path: Path):
    fixed = ('id = "t_scribe_{lane}", value = 1 }]', 'id = "t_scribe_t_a", value = 1 }]')
    r = rules_of(tmp_path, *only_joining("t_b"), fixed)
    assert open_twins(advance(new_save(r), r, AFTER_CAST), r) == [], "the lane that was cast has none"


def test_each_twin_held_back_names_its_own_lanes_feature(tmp_path: Path):
    r = rules_of(tmp_path)
    s = advance(new_save(r), r, AFTER_CAST)
    held = [c for c in TWINS if cards(s, r)[c].blocker is not None]
    assert len(held) == 2 and all(c in TWINS for c in held)
    assert [c for c in TWINS if cards(s, r)[c].blocker is None] == [c for c in TWINS if c not in held]


def tapped(s: Save, r: Rules, card: str, t: int, bar_s: int) -> tuple[Save, int]:
    """The save after a tap at `t` and the card's whole bar, and the time it is back."""
    return advance(decide(s, r, t, TapCard(CardId(card))), r, t + bar_s), t + bar_s


def way_entries(s: Save, r: Rules, card: str = "t_way") -> list[tuple[str, int]]:
    """The work entries on `card` that the one-off keeps, as (source, amount_bp)."""
    return [(str(m.source), m.amount_bp) for m in explain_work(s, r, CardId(card)).muls if m.source == "t_mark"]


def marked(r: Rules) -> tuple[Save, Save, int]:
    """A save before the one-off, the save after it, and the time it is back."""
    before = advance(new_save(r), r, 10)
    after, t = tapped(before, r, "t_mark", 10, MARK_S * 2)
    return before, advance(after, r, t + 100), t + 100


def test_the_one_off_keeps_a_sourced_entry_on_the_builds_work_and_on_no_other_card(tmp_path: Path):
    r = rules_of(tmp_path)
    before, after, _ = marked(r)
    way = next(c for c in r.cards if c.id == "t_way")
    assert (way.lane, way.cap) == ("hands", 6), "the build is the hands' alone, so one entry reaches every stage"
    assert way_entries(before, r) == []
    assert way_entries(after, r) == [("t_mark", 13333)]
    assert [c for c in ("t_read", "t_a_t_read", "t_mark") if way_entries(after, r, c)] == []
    assert "t_mark" not in cards(after, r), "a cap of one: the card is gone and the entry stays"


def stage_s(s: Save, r: Rules, at: int) -> int:
    """How long one stage tapped at `at` takes, in seconds."""
    done = cards(decide(s, r, at, TapCard(CardId("t_way"))), r)["t_way"].completes_at
    assert done is not None
    return done - at


def test_the_kept_entry_makes_each_stage_a_quarter_less_time_than_the_same_build_without_it(tmp_path: Path):
    """Against the same fixture with an entry of 10000 (no change). A work entry is a rate: 13333 is a quarter less time."""
    r = rules_of(tmp_path)
    plain = rules_of(tmp_path, ("amount_bp = 13333", "amount_bp = 10000"))
    (_, kept, t), (_, base, t2) = marked(r), marked(plain)
    assert t == t2 and stage_s(base, plain, t) == 2 * WAY_S
    assert abs(stage_s(kept, r, t) - stage_s(base, plain, t) * 3 // 4) <= 1, "three quarters, to the second"
    second = advance(decide(kept, r, t, TapCard(CardId("t_way"))), r, t + stage_s(kept, r, t))
    assert stage_s(second, r, second.time) == stage_s(kept, r, t), "the entry is not spent by a stage"


def test_a_one_off_with_the_entry_aimed_at_another_card_leaves_the_build_unshortened(tmp_path: Path):
    r = rules_of(tmp_path, ('{ target = "work", id = "t_way"', '{ target = "work", id = "t_read"'))
    _, after, _ = marked(r)
    assert way_entries(after, r) == [] and way_entries(after, r, "t_read") == [("t_mark", 13333)]
