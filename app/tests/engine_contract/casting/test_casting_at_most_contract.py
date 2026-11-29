"""A town card's `requires` may read the cast feature of its own lane with at_most (api/contract/town/casting.txt,
"CASTING", end of "Text"): the id's {lane} is replaced per lane as for at_least, so a card is out on the lane that holds the
role and in on the others. Written from that part."""
from pathlib import Path

from ashfall_app.engine import view

from casting_world import at, kills, rules_of

OUTSIDE = ('[[town_cards]]\nid = "{lane}_rest"\nlanes = ["t_a", "t_b"]\npresentation = "action"\nlabel_key = "t_c_chop"\n'
           'upside_key = "t_up"\nwork_s = 20\nmakes = [{ store = "t_heap", items_per_hour = 2 }, { store = "t_load", items_per_hour = 2 }]\n'
           'requires = [{ test = "at_most", subject_kind = "unlocked", unlock_kind = "feature", id = "lead_{lane}", value = 0 }]\n\n'
           '[[triggers]]\nid = "t_open_rest"\nwhen = { test = "after_time", value = 0 }\noutcome = { unlocks = ['
           '{ unlock_kind = "card", id = "t_a_rest" }, { unlock_kind = "card", id = "t_b_rest" }] }\n\n')


def blocked(tmp_path: Path, cast: bool) -> set[str]:
    """The `_rest` cards the view holds back (a blocker) after the play, the cast at 205 or never."""
    r = rules_of(tmp_path, extra=OUTSIDE, cast_at=205 if cast else 10_000)
    cards = view(at(r, {"t_a_chop": 1000}), r).cards
    assert {c.card for c in cards if c.card.endswith("_rest")} == {"t_a_rest", "t_b_rest"}
    return {c.card for c in cards if c.card.endswith("_rest") and c.blocker is not None}


@kills(38)
def test_a_town_card_requiring_at_most_zero_of_its_lanes_cast_feature_is_held_back_on_the_cast_lane_and_free_on_the_other(tmp_path: Path):
    assert blocked(tmp_path, cast=False) == set()
    assert blocked(tmp_path, cast=True) == {"t_a_rest"}
