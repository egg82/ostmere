"""The visit readout's new-card row (landings.line): each landing's first visits, overlapping windows counted once, the
chapter's last visit cutting a window short, and a chapter with no landing said so."""
from tests.daythree.counters.counters import Counts
from tests.weektwo.readouts import landings


def visits(*decides: int) -> list[Counts]:
    return [Counts(f"V{i}", 3600, 0, d) for i, d in enumerate(decides, start=1)]


def test_a_landings_first_visits_are_read_beside_every_visit():
    row = landings.line({"V2": ("walk_marker",)}, visits(0, 1, 2, 0))
    assert row == ("  after a new card: V2 walk_marker decide 1 2; first 2 visits after one: 2 visits, decide 3 (1.50 a visit)"
                   "; every visit: 4 visits, decide 3 (0.75 a visit)")


def test_overlapping_first_visits_count_once_and_the_last_visit_cuts_a_window():
    row = landings.line({"V1": ("a",), "V2": ("b", "c"), "V3": ("d",)}, visits(1, 0, 2))
    assert "V1 a decide 1 0; V2 b, c decide 0 2; V3 d decide 2;" in row
    assert "first 2 visits after one: 3 visits, decide 3 (1.00 a visit)" in row


def test_a_chapter_with_no_landing_says_so():
    assert landings.line({}, visits(0, 0, 0)) == "  after a new card: none"
