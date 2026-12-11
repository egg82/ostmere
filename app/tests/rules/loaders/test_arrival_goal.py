"""Three named arrivals, a long goal and a cast (api/contract/town/casting.txt, "CASTING"), on fixtures/arrivals/arrivalgoal.toml
merged onto the opening alone: a beat joins three lanes with their own split and two town cards each on those three only; a
staged hands build takes four stores and shows a glowing step that waits on a morning clock and a leave beat; the beat at
the step's finish opens a tier, joins a crew member, casts a role from the three by their card's counts, and stamps a place.
Each refusal and each other cast is the fixture edited, beside the control that loads."""
from pathlib import Path

import pytest

from ashfall_app.api.service import Game
from ashfall_app.engine import (
    AtLeast, CardId, CardShare, Mix, MixId, Rules, Save, SaveMix, StoreId, StoreValue, TapCard, Unlock, UnlockKind, Unlocked,
    Subject, advance, decide, new_save, view,
)
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules
from ashfall_app.saves.ruleset import ruleset

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "arrivals" / "arrivalgoal.toml"
TOWN = MixId("town:main")
HOUR = 3600
JOINED = 101
STEP = 2400
"""One tap's wait: a stage and the step each finish inside it."""
MORNING, LEFT = 40 * HOUR + 100, 50 * HOUR + 100
"""When the clock the arrival starts reads the step's 40 and the leave beat's 50."""
THREE = ("t_s1", "t_s2", "t_s3")
FOUR = ("t_a", "t_b", "t_c", "t_d")
LISTED = ', lanes = ["t_s1", "t_s2", "t_s3"]'
EARLY = ('[[triggers]]\nid = "t_early"\nwhen = { test = "after_time", value = 2000 }\n'
         'outcome = { casts = [{ role = "keeper", label_key = "t_role", patterns = ["{lane}_sort"]%s }] }\n\n[[places]]')


def feature(*ids: str) -> set[Unlock]:
    return {Unlock(UnlockKind.FEATURE, i) for i in ids}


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


def shares(**bp: int) -> dict[str, int]:
    """The town mix's basis points by card, `s1=1000` being t_s1's sort card."""
    return {f"t_{k}_sort": v for k, v in bp.items()}


def planted(r: Rules, by_card: dict[str, int]) -> Save:
    """Just after the three arrive, the town mix holding `by_card`, which the beat's counts then read."""
    s = advance(new_save(r), r, JOINED)
    mix = Mix(TOWN, tuple(CardShare(CardId(c), bp) for c, bp in by_card.items()))
    return decide(s, r, JOINED, SaveMix(mix))


def tap(s: Save, r: Rules, card: str, t: int) -> Save:
    return advance(decide(s, r, t, TapCard(CardId(card))), r, t + STEP)


def built(s: Save, r: Rules) -> tuple[Save, int]:
    """The four stages tapped one after another; the time after the last."""
    t = JOINED
    for _ in range(4):
        s, t = tap(s, r, "t_hall", t), t + STEP
    return s, t


def landed(r: Rules, by_card: dict[str, int]) -> Save:
    """The whole route: the arrival, the build, the step tapped once the clock and the leave beat allow, the beat."""
    s, _ = built(planted(r, by_card), r)
    return tap(s, r, "t_read", LEFT + 1)


def cast_of(path: Path, by_card: dict[str, int], role: str = "scribe") -> list[str]:
    r = to_rules(load_with(path))
    prefix = f"{role}_"
    return [u.id[len(prefix):] for u in view(landed(r, by_card), r).unlocked
            if u.kind == UnlockKind.FEATURE and u.id.startswith(prefix)]


def test_the_three_arrive_with_their_own_split_and_their_card_is_on_those_three_only():
    r = to_rules(load_with(FIXTURE))
    v = view(advance(new_save(r), r, JOINED), r)
    assert [b.lane for b in v.lanes if b.lane in THREE] == list(THREE)
    [on] = advance(new_save(r), r, JOINED).mixes
    assert {c.card: c.share_bp for c in on.components if isinstance(c, CardShare) and c.card.endswith("_sort")} == {f"{x}_sort": 10000 for x in THREE}
    assert sorted((c.lane, c.id) for c in r.cards if c.id.endswith("_sort")) == [(x, f"{x}_sort") for x in THREE]


def test_the_build_takes_four_stores_a_stage_and_shows_its_step_at_the_last():
    r = to_rules(load_with(FIXTURE))
    s, _ = built(planted(r, shares(s1=1000)), r)
    v = view(s, r)
    assert {x.store: x.segment.start_value for x in v.ledger if x.store in FOUR} == {k: 0 for k in FOUR}
    assert Unlock(UnlockKind.CARD, "t_read") in v.unlocked


def blocker(s: Save, r: Rules, t: int) -> Subject | None:
    """What the step waits on at `t`: the subject of the condition its card view reports, none once it can run."""
    [step] = [c for c in view(advance(s, r, t), r).cards if c.card == "t_read"]
    cond = None if step.blocker is None else step.blocker.condition
    return cond.subject if isinstance(cond, AtLeast) else None


def test_the_step_waits_on_its_morning_and_then_on_the_leave_beat_and_lands_after_both():
    r = to_rules(load_with(FIXTURE))
    s, _ = built(planted(r, shares(s1=1000)), r)
    assert blocker(s, r, MORNING - 10) == StoreValue(StoreId("t_clock"))
    assert blocker(s, r, MORNING + 10) == Unlocked(Unlock(UnlockKind.FEATURE, "t_left_on"))
    assert blocker(s, r, LEFT - 10) == Unlocked(Unlock(UnlockKind.FEATURE, "t_left_on"))
    assert blocker(s, r, LEFT + 10) is None
    assert Unlock(UnlockKind.FEATURE, "t_tier") not in view(advance(s, r, LEFT + 10), r).unlocked
    assert Unlock(UnlockKind.FEATURE, "t_tier") in view(tap(advance(s, r, LEFT), r, "t_read", LEFT + 1), r).unlocked


def test_the_beat_opens_the_tier_joins_the_crew_member_and_stamps_the_place_while_the_cast_takes_the_most_sorted():
    r = to_rules(load_with(FIXTURE))
    v = view(landed(r, shares(s1=1000, s2=3000, s3=2000)), r)
    assert feature("t_tier", "scribe_t_s2") <= set(v.unlocked)
    assert "t_k1" in [b.lane for b in v.lanes] and "t_gone" not in [b.lane for b in v.lanes]
    c = Game(load_with(FIXTURE), ruleset(load_with(FIXTURE), "test", 1)).content()
    [place] = [p for p in c.places if p.place == "t_town"]
    assert [(x.kind.value, x.after.id) for x in place.stamps] == [("town", "t_tier")]
    labels = {x.lane: [(lb.after, lb.label_key) for lb in x.later_labels] for x in c.lane_infos if x.lane in THREE}
    assert [lane for lane, ls in labels.items() if any(Unlock(UnlockKind.FEATURE, after.id) in v.unlocked for after, _ in ls)] == ["t_s2"]


@pytest.mark.parametrize("by_card,lane", [
    (shares(s1=3000, s2=1000, s3=2000), "t_s1"),
    (shares(s1=1000, s2=3000, s3=2000), "t_s2"),
    (shares(s1=1000, s2=2000, s3=3000), "t_s3"),
    (shares(s1=1000, s2=3000, s3=3000), "t_s2"),
], ids=["first", "middle", "last", "a tie goes to the earliest declared"])
def test_planted_counts_cast_the_lane_with_the_most_completions(tmp_path: Path, by_card: dict[str, int], lane: str):
    assert cast_of(FIXTURE, {**by_card, "t_old_work": 5000}) == [lane]


def test_no_counts_cast_the_first_declared_of_the_three_never_the_older_lane_declared_before_them(tmp_path: Path):
    assert cast_of(FIXTURE, {}) == ["t_s1"]
    assert cast_of(FIXTURE, {"t_old_work": 9000}) == ["t_s1"]
    unlisted = edited(tmp_path, (LISTED, ""))
    assert cast_of(unlisted, {}) == ["t_old"], "the control: without the list the older lane is the fallback"


def test_a_lane_already_cast_is_not_cast_again_and_the_next_best_of_the_three_takes_the_role(tmp_path: Path):
    by_card = {**shares(s1=1000, s2=3000, s3=2000)}
    early = edited(tmp_path, ('[[places]]', EARLY % LISTED))
    assert cast_of(early, by_card, "keeper") == ["t_s2"]
    assert cast_of(early, by_card) == ["t_s3"]


type Plant = tuple[str, str, tuple[tuple[str, str], ...]]
PLANTS: tuple[Plant, ...] = (
    ("a line before the beat", "text t_l_arrive: holds the slot {scribe}", (('"Three come."', '"{scribe} comes."'),)),
    ("a line gated on no feature of the role", "text t_l_after: holds the slot {scribe}",
     (('requires = [{ test = "at_least", subject_kind = "unlocked", unlock_kind = "feature", id = "scribe_t_s1", value = 1 }]\n', ''),)),
    ("a line gated on a feature of another role", "text t_l_after: holds the slot {scribe}",
     (('id = "scribe_t_s1", value = 1 }]\n', 'id = "t_left_on", value = 1 }]\n'),)),
)


def test_the_unedited_fixture_loads_with_its_slots_in_the_three_places_they_may_sit():
    o = load_with(FIXTURE)
    assert {k for k, v in o.text.items() if "{scribe}" in v} == {"t_l_s1_cast", "t_l_beat", "t_l_after"}


@pytest.mark.parametrize("plant", PLANTS, ids=lambda p: p[0])
def test_a_text_using_the_slot_where_it_can_show_before_the_cast_fails_the_loader_naming_the_key(tmp_path: Path, plant: Plant):
    _, message, edits = plant
    with pytest.raises(ValueError) as caught:
        load_with(edited(tmp_path, *edits))
    assert message in str(caught.value)
