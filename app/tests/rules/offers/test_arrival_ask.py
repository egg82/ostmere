"""Week eight's named arrival and arrival offer (docs/design/weeks/week-eight-plan.md, item 10, parts a and b), on
fixtures/arrivals/arrivalask.toml merged onto the opening alone: a person told by line is handed to a crew at their join; an
offer of a two-role kind joins two more to a crew on either answer, each keeping an entry sourced to itself, and the kind's rule
answers it. Each refusal is the fixture edited, beside the control that loads."""
from pathlib import Path

import pytest

from ashfall_app.api.service import Game
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AfterTime, AnswerId, AnswerKind, AnswerOffer, CardId, FlowKind, KindId, OfferId, Order, RateRef, RoleId,
    Rules, Save, SetOrders, StoreId, Unlock, UnlockKind, advance, decide, explain, new_save, view,
)
from ashfall_app.rules.checks.cards.answer_checks import one_off_answers, unlasting_offers, untallied_kinds
from ashfall_app.rules.entries.entries import OutcomeEntry
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules
from ashfall_app.saves.ruleset import ruleset

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "arrivals" / "arrivalask.toml"
SHOWN = 300
CREWS = {"t_w1": "t_field", "t_w2": "t_field", "t_b1": "t_road", "t_b2": "t_road"}
RATES = {"t_o_food": RateRef(CardId("t_stew"), FlowKind.MAKE, StoreId("t_pot")),
         "t_o_build": RateRef(CardId("t_quarry"), FlowKind.MAKE, StoreId("t_stone"))}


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


def items(s: Save, store: str) -> int:
    return next(st.segment.start_value for st in s.stores if st.store == StoreId(store)) // Q


def answers(s: Save) -> set[str]:
    return {u.id for u in s.unlocked if u.kind == UnlockKind.ANSWER}


def mark(s: Save, lane: str) -> bool | None:
    """The person's mark in the save: true runs their own split, false hands them to their crew, none before they join."""
    return next((ls.own_split for ls in s.lanes if ls.lane == lane), None)


def offered(s: Save, r: Rules) -> set[str]:
    return {str(o.offer) for o in view(s, r).offers}


def crew_of(o: Opening, lane: str) -> str | None:
    c = Game(o, ruleset(o, "test", 1)).content()
    return next(x.group for x in c.lane_infos if x.lane == lane)


def test_the_named_arrival_is_handed_to_the_road_crew_and_adds_one(rules: Rules, opening: Opening):
    early, late = advance(new_save(rules), rules, 99), advance(new_save(rules), rules, 100)
    joined = Unlock(UnlockKind.JOINED, "t_porter")
    assert (joined in early.unlocked, joined in late.unlocked, mark(late, "t_porter")) == (False, True, False)
    assert crew_of(opening, "t_porter") == "t_road"
    assert (items(early, "t_arrivals"), items(late, "t_arrivals")) == (0, 1)


def test_the_crew_with_fewer_members_takes_a_lane_that_lists_two(tmp_path: Path):
    two = edited(tmp_path, ('id = "t_porter"\nlabel_key = "t_l_person"\nruled = true\ntold = "line"\ncrews = ["t_road"]',
                            'id = "t_porter"\nlabel_key = "t_l_person"\nruled = true\ntold = "line"\ncrews = ["t_road", "t_field"]'))
    o = load_opening(OPENING, (two,))
    assert crew_of(o, "t_porter") == "t_road", "control: with no members either way the first listed crew takes them"
    assert crew_of(o, "t_w1") == "t_field"


@pytest.mark.parametrize(("name", "message", "edits"), [
    ("a named arrival with no crew", "joins t_porter without its own split, and the lane has no group",
     (('id = "t_porter"\nlabel_key = "t_l_person"\nruled = true\ntold = "line"\ncrews = ["t_road"]\n',
       'id = "t_porter"\nlabel_key = "t_l_person"\nruled = true\ntold = "line"\n'),)),
    ("a crew that is no pooled lane", "crews t_nowhere are not pooled lanes declared before it",
     (('told = "line"\ncrews = ["t_road"]\n\n[[lanes]]\nid = "t_w1"', 'told = "line"\ncrews = ["t_nowhere"]\n\n[[lanes]]\nid = "t_w1"'),)),
    ("a person told by line with no line", "joined t_porter, a line person, and writes no story line",
     (('line_keys = ["t_l_porter_in"], ', ''),)),
    ("two joined and one counted", "joins 2 not yet counted but adds 1",
     (('stores = [{ store = "t_arrivals", items = 2 }]\nunlocks = [{ unlock_kind = "card", id = "t_field_run" }]',
       'stores = [{ store = "t_arrivals", items = 1 }]\nunlocks = [{ unlock_kind = "card", id = "t_field_run" }]'),)),
    ("a crew card that is not the crew's", "t_o_food",
     (('card = "t_field_run", own_split = false },\n  { lane = "t_w2"', 'card = "t_road_run", own_split = false },\n  { lane = "t_w2"'),)),
])
def test_the_loader_refuses(tmp_path: Path, name: str, message: str, edits: tuple[tuple[str, str], ...]):
    with pytest.raises(ValueError, match=message):
        load_opening(OPENING, (edited(tmp_path, *edits),))


def shown(rules: Rules) -> Save:
    return advance(new_save(rules), rules, SHOWN)


@pytest.mark.parametrize(("which", "lanes", "other"), [("t_o_food", ("t_w1", "t_w2"), "t_o_build"),
                                                      ("t_o_build", ("t_b1", "t_b2"), "t_o_food")])
def test_each_answer_joins_two_to_its_crew_and_keeps_an_entry_sourced_to_itself(rules: Rules, opening: Opening, which: str, lanes: tuple[str, ...], other: str):
    before = shown(rules)
    assert "t_o_split" in offered(before, rules) and not answers(before)
    s = decide(before, rules, SHOWN, AnswerOffer(OfferId("t_o_split"), AnswerId(which)))
    assert {u.id for u in s.unlocked if u.kind == UnlockKind.JOINED} >= set(lanes)
    assert items(s, "t_arrivals") - items(before, "t_arrivals") == 2
    assert [mark(s, x) for x in lanes] == [False, False] and {crew_of(opening, x) for x in lanes} == {CREWS[lanes[0]]}
    assert [str(m.source) for m in explain(s, rules, RATES[which]).muls] == [which]
    assert explain(s, rules, RATES[other]).muls == ()


def test_the_kinds_roles_are_counted_one_each_by_the_answer_given(rules: Rules):
    food = decide(shown(rules), rules, SHOWN, AnswerOffer(OfferId("t_o_split"), AnswerId("t_o_food")))
    build = decide(shown(rules), rules, SHOWN, AnswerOffer(OfferId("t_o_split"), AnswerId("t_o_build")))
    assert [items(food, "t_work_food"), items(food, "t_work_build")] == [1, 0]
    assert [items(build, "t_work_food"), items(build, "t_work_build")] == [0, 1]


@pytest.mark.parametrize(("role", "which"), [("food", "t_o_food"), ("build", "t_o_build")])
def test_the_kinds_rule_answers_the_offer_with_its_role_when_it_shows(rules: Rules, role: str, which: str):
    s = new_save(rules)
    rule = Order(AfterTime(0), AnswerKind(KindId("t_work"), RoleId(role)))
    s = decide(advance(s, rules, 10), rules, 10, SetOrders((*s.orders, rule)))
    assert answers(advance(s, rules, 150)) == set(), "not before it shows"
    assert answers(advance(s, rules, 250)) == {which}
    assert answers(advance(new_save(rules), rules, 250)) == set(), "control: no rule, no answer"


def with_outcomes(o: Opening, offer: str, outcome: OutcomeEntry) -> Opening:
    offers = [x.model_copy(update={"answers": [a.model_copy(update={"outcome": outcome}) for a in x.answers]}) if x.id == offer else x
              for x in o.offers]
    return o.model_copy(update={"offers": offers})


def without_tallies(o: Opening) -> Opening:
    bare = [k.model_copy(update={"roles": [r.model_copy(update={"tally": None}) for r in k.roles]}) for k in o.offer_kinds]
    return o.model_copy(update={"offer_kinds": bare})


def test_every_answer_keeps_something_lasting_and_each_role_is_counted(opening: Opening):
    assert [unlasting_offers(opening), one_off_answers(opening), untallied_kinds(opening)] == [[], [], []]
    one = next(a.outcome for x in opening.offers if x.id == "t_o_split" for a in x.answers)
    same = with_outcomes(opening, "t_o_split", one)
    assert unlasting_offers(same) == [], "control: the roles' tallies alone tell the answers apart"
    assert unlasting_offers(without_tallies(same)) == ["t_o_split"]
    assert untallied_kinds(without_tallies(opening)) == ["t_work"]
