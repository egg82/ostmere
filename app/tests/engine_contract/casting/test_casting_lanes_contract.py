"""A role's authored candidate list (api/contract/town/casting.txt, "CASTING", the `lanes` field of a cast): the role goes to
the best of the listed lanes only, the list's order means nothing, a tie through every pattern goes to the earliest declared
of the listed, and the loader refuses a list that cannot be read. Written blind from that part."""
from pathlib import Path

import pytest

from casting_world import PEOPLE, at, counts, game, held, kills, lead_of, rules_of


def listing(*lanes: str, patterns: str = '"{lane}_chop"') -> str:
    names = ", ".join(f'"{x}"' for x in lanes)
    return f'{{ role = "lead", label_key = "t_role", patterns = [{patterns}], lanes = [{names}] }}'


GATE = '{ test = "at_least", subject_kind = "unlocked", unlock_kind = "feature", id = "%s", value = 1 }'
BY = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=2000, t_m_chop=500)
"""b has the most chops (6), then c (4), a (2), m (1)."""


def gated_on(feature: str) -> dict[str, str]:
    return dict(extra=f'[[triggers]]\nid = "t_after"\nwhen = {GATE % feature}\noutcome = {{ line_keys = ["t_l_x"] }}\n\n',
                extra_kinds='t_l_x = "story"\n', extra_text='t_l_x = "Here."\n')


@kills(39, 40)
def test_the_listed_lane_with_the_most_completions_holds_the_role_though_an_unlisted_lane_has_more(tmp_path: Path):
    n = counts(tmp_path, BY)
    assert [n[f"t_{x}_chop"] for x in "abcm"] == [2, 6, 4, 1]
    assert lead_of(tmp_path, BY, casts=listing("t_a", "t_c")) == ["t_c"]


@kills(39)
def test_the_last_listed_lane_and_a_listed_lane_that_trails_both_take_part(tmp_path: Path):
    """Every listed lane is in the running: m, the last declared, wins with the most among the listed."""
    by = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=500, t_m_chop=2000)
    assert lead_of(tmp_path, by, casts=listing("t_a", "t_c", "t_m")) == ["t_m"]
    assert lead_of(tmp_path, by, casts=listing("t_c", "t_m")) == ["t_m"]
    assert lead_of(tmp_path, by, casts=listing("t_c", "t_a")) == ["t_a"]


@kills(40)
def test_an_unlisted_lane_is_never_cast_even_when_every_listed_lane_has_nothing(tmp_path: Path):
    by = dict(t_b_chop=3000)
    assert counts(tmp_path, by)["t_b_chop"] == 6
    assert lead_of(tmp_path, by, casts=listing("t_a", "t_c")) == ["t_a"]


@kills(41)
def test_a_tie_through_every_pattern_goes_to_the_earliest_declared_of_the_listed_not_of_all(tmp_path: Path):
    """a has the most (unlisted); b and c, listed, have none: the earliest declared of the two, b."""
    by = dict(t_a_chop=3000)
    assert counts(tmp_path, by)["t_a_chop"] == 6
    assert lead_of(tmp_path, by, casts=listing("t_b", "t_c")) == ["t_b"]
    assert lead_of(tmp_path, {}, casts=listing("t_c", "t_m")) == ["t_c"]


@kills(41)
def test_the_fallback_among_the_listed_skips_a_listed_lane_that_has_not_joined(tmp_path: Path):
    assert lead_of(tmp_path, {}, joins={"t_b": 300}, casts=listing("t_b", "t_c")) == ["t_c"]


@kills(42)
def test_the_lists_order_is_not_a_priority_a_tie_goes_to_the_earliest_declared(tmp_path: Path):
    """The list names c before a; a and c tie on chops (4), so a, declared first, holds it."""
    by = dict(t_a_chop=2000, t_c_chop=2000, t_b_chop=3000)
    assert lead_of(tmp_path, by, casts=listing("t_c", "t_a")) == ["t_a"]
    assert lead_of(tmp_path, {}, casts=listing("t_m", "t_c", "t_b")) == ["t_b"]


def test_the_lists_order_does_not_override_the_counts(tmp_path: Path):
    assert lead_of(tmp_path, BY, casts=listing("t_a", "t_b", "t_c")) == ["t_b"]
    assert lead_of(tmp_path, BY, casts=listing("t_c", "t_b", "t_a")) == ["t_b"]


def test_a_cast_with_no_list_is_the_same_cast_as_a_list_of_every_single_person(tmp_path: Path):
    listed = listing(*PEOPLE)
    assert lead_of(tmp_path, BY) == lead_of(tmp_path, BY, casts=listed) == ["t_b"]
    assert lead_of(tmp_path, {}) == lead_of(tmp_path, {}, casts=listed) == ["t_a"]


def test_the_served_lanes_of_a_role_are_the_listed_lanes_in_declared_order_with_their_features(tmp_path: Path):
    [lead] = game(tmp_path, casts=listing("t_c", "t_a")).content().cast_infos
    assert [(x.lane, x.feature) for x in lead.lanes] == [("t_a", "lead_t_a"), ("t_c", "lead_t_c")]


@kills(44)
def test_a_cast_feature_of_an_unlisted_lane_is_unknown_and_a_listed_ones_is_not(tmp_path: Path):
    rules_of(tmp_path, casts=listing("t_a", "t_c"), **gated_on("lead_t_c"))
    with pytest.raises(ValueError):
        rules_of(tmp_path, casts=listing("t_a", "t_c"), **gated_on("lead_t_b"))
    rules_of(tmp_path, **gated_on("lead_t_b"))


@kills(40)
def test_the_view_holds_only_a_listed_lanes_feature_after_the_cast(tmp_path: Path):
    r = rules_of(tmp_path, casts=listing("t_a", "t_c"))
    assert held(at(r, BY), r) == ["t_c"]


@kills(43)
@pytest.mark.parametrize("lane", ["t_p", "t_pot", "hands", "t_none"])
def test_a_listed_lane_that_is_no_single_person_is_refused_naming_role_and_lane(tmp_path: Path, lane: str):
    rules_of(tmp_path, casts=listing("t_a", "t_c"))
    with pytest.raises(ValueError, match=rf"casts lead on {lane}, which is no candidate lane"):
        rules_of(tmp_path, casts=listing("t_a", lane))


@kills(45)
def test_a_lane_listed_twice_is_refused(tmp_path: Path):
    with pytest.raises(ValueError, match=r"casts lead on t_c twice"):
        rules_of(tmp_path, casts=listing("t_c", "t_a", "t_c"))


@kills(46)
def test_an_empty_list_is_refused_at_the_entry(tmp_path: Path):
    rules_of(tmp_path)
    with pytest.raises(ValueError, match="lanes"):
        rules_of(tmp_path, casts=listing())
