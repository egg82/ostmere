"""What the Town view asks the player to tune, reported per chapter end (tests/rules/play/readouts/town_readout.py) and never refused:
how many is a feel (docs/decisions/people.md, "The mark: who keeps their own split"). What is refused is structure: a card a
crew member does with no kinds (rules/groups.py, check_crew_work). On the shipped chapters, with planted changes."""
import pytest

from ashfall_app.rules.groups import check_groups, with_crews
from ashfall_app.rules.entries.lane_entries import LaneEntry
from ashfall_app.rules.schema import Opening
from tests import readout_snapshot as rs
from tests.rules.play.readouts import town_readout
from tests.rules.play.readouts.town_readout import town_managed


def without_marks(o: Opening, *triggers: str) -> Opening:
    assert set(triggers) <= {t.id for t in o.triggers}, triggers
    return o.model_copy(update={"triggers": [t.model_copy(update={"outcome": t.outcome.model_copy(update={"marks": []})})
                                             if t.id in triggers else t for t in o.triggers]})


def without_retires(o: Opening, trigger: str) -> Opening:
    """`o` with `trigger`'s outcome retiring nothing."""
    assert trigger in {t.id for t in o.triggers}, trigger
    return o.model_copy(update={"triggers": [t.model_copy(update={"outcome": t.outcome.model_copy(update={"unlocks": [
        u for u in t.outcome.unlocks if u.unlock_kind != "retired"]})}) if t.id == trigger else t for t in o.triggers]})


def on_lanes(o: Opening, card: str, *lanes: str) -> Opening:
    """`o` with the town card `card` also fanned out to `lanes`."""
    assert card in {tc.id for tc in o.town_cards}, card
    return o.model_copy(update={"town_cards": [tc.model_copy(update={"lanes": [*tc.lanes, *lanes]}) if tc.id == card else tc
                                               for tc in o.town_cards]})


def test_the_committed_readouts_are_the_ones_the_town_writes():
    assert rs.stray("town", town_readout.NAMES) == ([], [])


@pytest.fixture(scope="module")
def readout() -> str:
    """The readout's walk over every chapter's end, built once in setup: it is a line per chapter by definition, so it
    belongs to the fixture's own ceiling and not to the test's."""
    return town_readout.readouts()["town"]


def test_the_town_readout_is_reported(readout: str):
    text = readout
    assert len(text.splitlines()) == len(town_readout.CHAPTERS) + 1
    rs.check("town", text)


def with_role(o: Opening, card: str, role_card: str) -> Opening:
    """`o` with the card `card` also requiring what the card `role_card` requires: a second role card on its lane."""
    needs = next(c.requires for c in o.cards if c.id == role_card)
    assert card in {c.id for c in o.cards} and needs, (card, role_card)
    return o.model_copy(update={"cards": [c.model_copy(update={"requires": [*c.requires, *needs]}) if c.id == card else c
                                          for c in o.cards]})


def test_the_shipped_town_keeps_its_notables_and_hands_the_rest_to_groups(shipped_opening: Opening):
    own, groups = town_managed(shipped_opening)
    assert list(own) == ["n1", "n3"]
    assert set(groups) == {"g_field", "g_hearth", "g_road"}
    assert {"n32", "n33", "n43"} <= set(groups["g_hearth"])
    assert "n11" not in groups["g_field"]


def test_a_cast_person_with_one_role_card_is_no_thing_to_tune_whatever_else_their_lane_holds(shipped_opening: Opening):
    """n31, the scribe's pick, keeps their own split at the end with one role card to run; without the retire beside their
    mark their sort card is left too, which is no role card, so they are still no thing. That card made a second role card
    makes them one."""
    own, groups = town_managed(shipped_opening)
    assert "n31" not in own and all("n31" not in m for m in groups.values())
    kept = without_retires(shipped_opening, "t_scribe_reads_n31")
    assert "n31" not in town_managed(kept)[0]
    assert town_managed(with_role(kept, "n31_sort_pages", "n31_read_pages"))[0].get("n31") == 2


def test_a_cast_lane_with_one_role_card_is_no_thing_to_tune_and_a_second_role_card_makes_it_one(shipped_opening: Opening):
    """n2, the tracker's pick, has many cards on its lane and one role card (n2_track, by its requires): it is no thing and
    in no crew. Its stew made a second role card makes it one, with two cards to run."""
    own, groups = town_managed(shipped_opening)
    assert "n2" not in own and all("n2" not in m for m in groups.values())
    assert town_managed(with_role(shipped_opening, "n2_stew", "n2_track"))[0].get("n2") == 2


@pytest.mark.parametrize(("withheld", "named"), [
    (("t_family_groups",), ["n5", "n7"]),
    (("t_choir_groups_beds", "t_choir_groups_road"), ["n8", "n9", "n10"]),
    (("t_cutter_groups_beds", "t_cutter_groups_road"), ["n12"]),
], ids=["day eleven's family", "day eighteen's three", "day eighteen's sister"])
def test_a_newcomer_left_with_a_bar_is_reported_as_a_person_and_nothing_fails(shipped_opening: Opening,
                                                                              withheld: tuple[str, ...], named: list[str]):
    planted = without_marks(shipped_opening, *withheld)
    check_groups(planted)
    own, groups = town_managed(planted)
    assert all(lane in own and all(lane not in m for m in groups.values()) for lane in named)


def test_a_town_card_a_crew_member_does_must_say_its_kinds(shipped_opening: Opening):
    check_groups(shipped_opening)
    unsaid = shipped_opening.model_copy(update={"town_cards": [tc.model_copy(update={"kinds": None}) if tc.id == "{lane}_fog_fish" else tc
                                                               for tc in shipped_opening.town_cards]})
    with pytest.raises(ValueError, match=r"town card \{lane\}_fog_fish: is done by a crew member and has no `kinds`"):
        check_groups(unsaid)


def test_a_crew_is_never_listed_by_hand(shipped_opening: Opening):
    with pytest.raises(ValueError, match=r"town card \{lane\}_fog_fish: lists crews g_hearth in lanes"):
        check_groups(on_lanes(shipped_opening, "{lane}_fog_fish", "g_hearth"))


PEOPLE = {f"n{i}" for i in range(2, 13)}


def lane(lane_id: str, *, crews: tuple[str, ...] = (), group: str | None = None, pooled: bool = False) -> LaneEntry:
    return LaneEntry(id=lane_id, label_key="x", ruled=True, pooled=pooled, crews=list(crews), group=group)


def test_a_person_goes_to_the_smallest_crew_they_can_join_and_a_tie_to_the_first_listed():
    placed = with_crews([lane("a", pooled=True), lane("b", pooled=True), lane("p", crews=("a", "b")), lane("q", crews=("a", "b")),
                         lane("r", crews=("a", "b")), lane("s", group="b"), lane("t", crews=("a", "b")), lane("u", crews=("b",))])
    assert {x.id: x.group for x in placed if not x.pooled} == {"p": "a", "q": "b", "r": "a", "s": "b", "t": "a", "u": "b"}
    assert all(not x.crews for x in placed)
    assert with_crews(placed) == placed                                             # placed once: a later chapter leaves them


def test_a_crew_not_declared_before_the_person_or_a_group_beside_crews_is_refused():
    with pytest.raises(ValueError, match="lane p: crews a are not pooled lanes declared before it"):
        with_crews([lane("p", crews=("a",)), lane("a", pooled=True)])
    with pytest.raises(ValueError, match="lane p: sets both group and crews"):
        with_crews([lane("a", pooled=True), lane("p", crews=("a",), group="a")])


def test_the_shipped_people_are_placed_one_to_a_crew_in_turn(shipped_opening: Opening):
    placed = {x.id: x.group for x in shipped_opening.lanes if x.group is not None and x.id in PEOPLE}
    assert placed == {"n2": "g_field", "n4": "g_hearth", "n5": "g_field", "n6": "g_hearth", "n7": "g_field", "n8": "g_hearth",
                      "n9": "g_field", "n10": "g_hearth", "n11": "g_hearth", "n12": "g_field"}


def test_a_hand_written_card_stands_for_the_town_card_on_its_own_lane(shipped_opening: Opening):
    cards = {c.id: c for c in shipped_opening.cards}
    assert cards["n2_watch"].label_key == "c_n2_watch" and cards["n5_watch"].label_key == "c_lane_watch"
    check_groups(shipped_opening)
    with pytest.raises(ValueError, match=r"town card \{lane\}_watch: own lane n13 has no hand-written card n13_watch on it"):
        check_groups(on_lanes(shipped_opening, "{lane}_watch", "n13").model_copy(update={"town_cards": [
            tc.model_copy(update={"own": [*tc.own, "n13"]}) if tc.id == "{lane}_watch" else tc
            for tc in on_lanes(shipped_opening, "{lane}_watch", "n13").town_cards]}))
