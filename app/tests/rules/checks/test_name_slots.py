"""A person's name slot (api/contract/wire/text-and-numbers.txt, "Text and numbers", {<lane>}): a lane's name_key is a text key, served on
its LaneInfo, and a text's slot naming a lane must name one with a name_key; a digit in a slot's name is not a number."""
import pytest

from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.checks.text.name_checks import SLOT
from ashfall_app.rules.schema import CHAPTERS, IN_WRITING, Opening, load_opening
from tests.shipped_ruleset import ShippedRuleset


@pytest.fixture(scope="module")
def everything(shipped_opening: Opening) -> Opening:
    """Every chapter, those in writing too: the session's shipped opening while none is in writing."""
    return load_opening(chapters=(*CHAPTERS, *IN_WRITING)) if IN_WRITING else shipped_opening


def with_text(o: Opening, **text: str) -> Opening:
    return o.model_copy(update={"text": {**o.text, **text}})


def test_every_person_who_joins_has_a_name_and_their_named_label_is_theirs(everything: Opening):
    o = everything
    named = {x.id: x for x in o.lanes if x.name_key is not None}
    assert set(named) == {"n1", "n2", "n3", "n4", "n5", "n6", "n7", "n8", "n9", "n10", "n11", "n12", "n13", "n14", "n15", "n24", "n25", "n26", "n27", "n28", "n31", "n32", "n33", "n43"}
    for lane in named.values():
        assert lane.name_key is not None and o.text[lane.name_key]
        assert o.text[lane.later_labels[-1].label_key] == "{%s}'s hands" % lane.id


def test_a_ruled_lanes_label_is_descriptive_until_the_game_says_the_name(everything: Opening):
    """A person's lane appears before their name is told: its own label names no one, and only the label that comes
    with the telling holds their name's slot."""
    o = everything
    ruled = [x for x in o.lanes if x.ruled and x.name_key is not None]
    assert ruled
    for lane in ruled:
        assert not SLOT.search(o.text[lane.label_key]), lane.id
        assert [SLOT.findall(o.text[x.label_key]) for x in lane.later_labels] == [[lane.id]] * len(lane.later_labels)


def test_no_lane_label_shows_a_raw_slot(everything: Opening):
    """Control: a label's slot counts as raw when its lane has no name to fill it with; the fake lane id proves it can."""
    o = everything
    names = {x.id for x in o.lanes if x.name_key is not None}

    def raw(text: str) -> list[str]:
        return [s for s in SLOT.findall(text) if s not in names]

    labels = [k for x in o.lanes for k in (x.label_key, *(y.label_key for y in x.later_labels))]
    assert len(labels) > 10 and raw("{nobody}'s hands") == ["nobody"]
    assert [k for k in labels if raw(o.text[k])] == []


def test_the_content_serves_each_lanes_name_key(shipped_opening: Opening, shipped_ruleset: ShippedRuleset):
    infos = {x.lane: x.name_key for x in shipped_ruleset.game_of(shipped_opening).content().lane_infos}
    assert infos["n2"] == "name_n2" and infos["hands"] is None and infos["n1"] == "name_n1"


def test_a_slot_naming_a_named_lane_passes_and_holds_no_digit(everything: Opening):
    """Control: the checks pass a line that names a named person, so the failures below are the rule's doing."""
    check_opening(with_text(everything, l_his_watch="{n2} sits with {n3} and {n4}."))


def test_a_slot_naming_a_lane_with_no_name_fails(everything: Opening):
    with pytest.raises(ValueError, match="names lane smoke, which has no name_key"):
        check_opening(with_text(everything, l_his_watch="{smoke} sits down."))


def test_a_digit_outside_a_slot_still_fails(everything: Opening):
    with pytest.raises(ValueError, match="holds a digit"):
        check_opening(with_text(everything, l_his_watch="{n2} sits down 2 times."))


def test_a_name_key_missing_from_text_fails(everything: Opening):
    o = everything
    text = {k: v for k, v in o.text.items() if k != "name_n2"}
    with pytest.raises(ValueError, match="'name_n2' is not in text"):
        check_opening(o.model_copy(update={"text": text}))
