"""A cast role's building cards and a capped one-off (week-seven-plan item 5), on fixtures/castcards/castcards.toml merged
onto the opening alone, read through the engine's view. The role's hands card and its twin on the cast lane only, each
turning two stores into one; a one-off whose completion keeps a lasting entry, sourced, on every run card's work; a
one-off capped at three whose third completion shows a glowing step on a morning countdown. The plants are the fixture
edited, each turning the reading it names."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE, AtLeast, CardId, CardView, Rules, Save, StoreId, TapCard, Unlock, Unlocked, UnlockKind, advance, decide,
    explain_work, new_save, value_at, view,
)
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, load_opening

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "castcards" / "castcards.toml"
LANES = ("cc_a", "cc_b", "cc_c")
TWINS = tuple(f"{lane}_cc_forge" for lane in LANES)
RUNS = ("cc_run", *(f"{lane}_cc_run" for lane in LANES))
HOUR = 3600
AFTER_CAST = 2000
"""The cast lands at 1000 s; nothing is due between."""
ANCHOR_JOIN = 'id = "cc_join_{}"\nwhen = {{ test = "after_time", value = 0 }}'
TRY_S = 60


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


def only_joining(lane: str) -> tuple[tuple[str, str], ...]:
    """Edits holding every lane but `lane` back until after the cast, so the cast has one person to give the role."""
    return tuple((ANCHOR_JOIN.format(x), ANCHOR_JOIN.format(x).replace("value = 0", "value = 5000"))
                 for x in LANES if x != lane)


def cards(s: Save, r: Rules) -> dict[str, CardView]:
    return {c.card: c for c in view(s, r).cards}


def open_twins(s: Save, r: Rules) -> list[str]:
    """The forge twins a tap could start now (no blocker)."""
    return [c for c in TWINS if c in cards(s, r) and cards(s, r)[c].blocker is None]


def stored(s: Save, r: Rules, store: str, t: int) -> int:
    return value_at(next(x.segment for x in view(s, r).ledger if x.store == StoreId(store)), t)


@pytest.mark.parametrize("lane", LANES)
def test_the_twin_is_open_on_the_cast_lane_alone_whoever_is_cast(tmp_path: Path, lane: str):
    r = rules_of(tmp_path, *only_joining(lane))
    assert open_twins(advance(new_save(r), r, 500), r) == [], "no lane has it before the cast"
    s = advance(new_save(r), r, AFTER_CAST)
    held = [u.id for u in view(s, r).unlocked if u.kind == UnlockKind.FEATURE and u.id.startswith("cc_hammer_")]
    assert held == [f"cc_hammer_{lane}"]
    assert open_twins(s, r) == [f"{lane}_cc_forge"]
    assert cards(s, r)["cc_forge"].blocker is None, "the hands' card is no lane's"


def test_a_require_naming_a_fixed_lanes_feature_leaves_the_cast_lane_without_its_twin(tmp_path: Path):
    """The plant: the twins' require edited from its own lane's feature to a fixed lane's."""
    fixed = ('id = "cc_hammer_{lane}", value = 1 }]\npresentation = "action"\nlabel_key = "cc_c_forge"',
             'id = "cc_hammer_cc_a", value = 1 }]\npresentation = "action"\nlabel_key = "cc_c_forge"')
    r = rules_of(tmp_path, *only_joining("cc_b"), fixed)
    assert open_twins(advance(new_save(r), r, AFTER_CAST), r) == [], "the lane that was cast has none"


def test_each_twin_that_is_held_back_names_its_own_lanes_feature(tmp_path: Path):
    r = rules_of(tmp_path)
    s = advance(new_save(r), r, AFTER_CAST)
    named = {c: b.condition for c in TWINS if (b := cards(s, r)[c].blocker) is not None}
    assert named == {c: AtLeast(Unlocked(Unlock(UnlockKind.FEATURE, f"cc_hammer_{c[:4]}")), 1, 1)
                     for c in ("cc_b_cc_forge", "cc_c_cc_forge")}


def test_every_forge_card_turns_two_stores_into_one(tmp_path: Path):
    r = rules_of(tmp_path)
    forge = [c for c in r.cards if c.id in ("cc_forge", *TWINS)]
    assert len(forge) == 4
    for c in forge:
        takes, makes = sorted(str(i.store) for i in c.inputs), [str(o.store) for o in c.outcome.stores]
        assert (takes, makes) == (["cc_ore", "cc_wood"], ["cc_iron"]), c.id
    s = advance(new_save(r), r, 10)
    done = advance(decide(s, r, 10, TapCard(CardId("cc_forge"))), r, 10 + 600)
    assert stored(done, r, "cc_iron", 10 + 600) - stored(s, r, "cc_iron", 10) == QUANTITY_SCALE


def tapped(s: Save, r: Rules, card: str, t: int, bar_s: int) -> tuple[Save, int]:
    """The save after a tap at `t` and the card's whole bar, and the time it is back."""
    return advance(decide(s, r, t, TapCard(CardId(card))), r, t + bar_s), t + bar_s


def work_entries(s: Save, r: Rules) -> dict[str, list[tuple[str, int]]]:
    """Each card's work entries the one-off keeps, as (source, amount_bp): the opening's own (a tired person's) are not its."""
    return {c: [(str(m.source), m.amount_bp) for m in explain_work(s, r, CardId(c)).muls if m.source == "cc_tyres"]
            for c in (*RUNS, "cc_forge")}


def after_the_tyres(tmp_path: Path, *edits: tuple[str, str]) -> tuple[Save, Rules, Save]:
    r = rules_of(tmp_path, *edits)
    s = advance(new_save(r), r, 10)
    done, _ = tapped(s, r, "cc_tyres", 10, 600)
    return advance(done, r, 5000), r, s


def test_the_one_off_keeps_a_sourced_entry_on_every_run_cards_work_for_good(tmp_path: Path):
    s, r, before = after_the_tyres(tmp_path)
    assert work_entries(before, r) == {c: [] for c in (*RUNS, "cc_forge")}
    assert work_entries(s, r) == {**{c: [("cc_tyres", 13333)] for c in RUNS}, "cc_forge": []}
    assert "cc_tyres" not in cards(s, r), "a cap of one: the card is gone and the entry stays"


def test_the_one_off_makes_every_run_card_faster_not_slower(tmp_path: Path):
    """A work entry is a rate: under 10000 slows the card. Same time, same rules, with and without the one-off."""
    s, r, _ = after_the_tyres(tmp_path)
    untouched = advance(new_save(r), r, 5000)
    for c in RUNS:
        assert explain_work(s, r, CardId(c)).per_hour > explain_work(untouched, r, CardId(c)).per_hour, c


def test_a_planted_entry_left_off_one_run_card_turns_the_reading_red(tmp_path: Path):
    dropped = '  { target = "work", id = "cc_c_cc_run", kind = "mul_bp", amount_bp = 13333, source = "cc_tyres" },\n'
    s, r, _ = after_the_tyres(tmp_path, (dropped, ""))
    assert work_entries(s, r)["cc_c_cc_run"] == [] and work_entries(s, r)["cc_run"] == [("cc_tyres", 13333)]


def tries(r: Rules, count: int) -> tuple[Save, int]:
    """`count` tries tapped back to back from 10 s; the save and the time the last one lands."""
    s, t = advance(new_save(r), r, 10), 10
    for _ in range(count):
        s, t = tapped(s, r, "cc_try", t, TRY_S)
    return s, t


def test_the_third_try_shows_the_glowing_step_on_a_countdown_and_the_morning_lands_it(tmp_path: Path):
    r = rules_of(tmp_path)
    two, _ = tries(r, 2)
    assert "cc_step" not in cards(two, r) and "cc_try" in cards(two, r)
    three, t3 = tries(r, 3)
    step = cards(three, r)["cc_step"]
    assert next(c for c in r.cards if c.id == "cc_step").glows
    assert "cc_try" not in cards(three, r), "a cap of three"
    assert step.blocker is not None and step.blocker.ready_at is not None, "the countdown the face draws"
    at = step.blocker.ready_at
    assert at == 12 * HOUR, "the morning: twelve hours of the clock, which has run since the open beat"
    assert at > t3 and cards(advance(three, r, at - 1), r)["cc_step"].blocker is not None
    ready = advance(three, r, at)
    assert cards(ready, r)["cc_step"].blocker is None
    started = decide(ready, r, at, TapCard(CardId("cc_step")))
    lands = cards(started, r)["cc_step"].completes_at
    assert lands is not None
    done = advance(started, r, lands)
    assert any(u.id == "cc_stepped" for u in view(done, r).unlocked), "the step lands at its clock"

