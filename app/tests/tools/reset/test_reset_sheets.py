"""The checker finds each planted fault, and a run keeps the rules the sheets rely on."""
from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path

import pytest
import sheet_check as check
import sheet_conditions as conditions
import sheet_standing as standing
import sheet_walk as walk
from sheet_model import Record, Run, Sheet, load, played, record, story_order
from sheet_play import Table
from sheet_words import spoken
from sheets import ROOT

SHEETS = played(load(ROOT, "i-1"))
ALL = [c["id"] for c in SHEETS[0]["play"]]


def line(sheet: Sheet, name: str) -> Record:
    return next(x for x in sheet["lines"] if x["id"] == name)


def without(sheet: Sheet, where: str) -> None:
    sheet.records["lines"] = [x for x in sheet["lines"] if x["in"] != where]


def play(run: Run, order: list[str], away: int = 0, sheets: list[Sheet] = SHEETS, **answers: str) -> str:
    table = Table(sheets, run)
    for offer, answer in answers.items():
        table.answer(offer, answer)
    return table.visit(order, away)


PLANTS: dict[str, tuple[Callable[[Sheet], object], str]] = {
    "a beat that isn't there": (lambda s: s["beats"][1].update(when="seen:K99"), "no seen called 'K99'"),
    "waiting for a scene a card brings": (lambda s: s["beats"][1].update(when="!waits:K1"), "no waits called 'K1'"),
    "a value no choice has": (lambda s: s["people"][1].update(when="o_stay=roof"), "never 'roof'"),
    "a broken condition": (lambda s: s["scene"][1].update(when="(seen:K1"), "don't match"),
    "a rule that reads nothing": (lambda s: s["states"][8]["rule"][0].update(when="gone"), "no state called 'gone'"),
    "an answer nobody reacts to": (lambda s: without(s, "o_stay=no"), "nobody reacts to no"),
    "left with no reaction": (lambda s: without(s, "o_bank=left"), "nobody reacts to left"),
    "a change nobody notices": (lambda s: without(s, "o_bank>his"), "nobody reacts to his as a change"),
    "an answer storing nonsense": (lambda s: s["offers"][0]["answers"][0]["sets"].update(o_stay="roof"), "sets o_stay=roof"),
    "never left, and no reason": (lambda s: s["offers"][0].update(left=None), "no line says what waits"),
    "a told line nobody sees": (lambda s: line(s, s["offers"][0]["told"]).update({"in": "card:bay"}), "where nobody sees it"),
    "a closed row with no question": (lambda s: s["offers"].append({**s["offers"][0], "id": "o_new"}), "offer o_new: no line asks it in a closed row"),
    "a version nothing can reach": (lambda s: line(s, "K3.2").update(when="always"), "hides the versions after it"),
    "no version that always fits": (lambda s: line(s, "K1.1").update(when="o_stay=no"), "no version that always fits"),
    "a line with no place": (lambda s: line(s, "K1.1").update({"in": "K77"}), "plays nowhere"),
    "somebody who isn't in the scene": (lambda s: line(s, "K2.3").update(who="lucy"), "lucy isn't in that scene"),
    "a blank with no filling": (lambda s: line(s, "K1.1").update(text="{x} ways out."), "don't match its fills"),
    "two records with one id": (lambda s: s["beats"].append(s["beats"][0]), "declared 2 times"),
    "a scene with no words": (lambda s: without(s, "SL1"), "has no words"),
    "a scene that undoes no card": (lambda s: s["beats"][0].update(reopens=[{"when": "always", "card": "barn"}]), "reopens no card: barn"),
    "a bill that waits for nothing real": (lambda s: s["beats"][0].update(bill_from="seen:K99"), "no seen called 'K99'"),
    "a scene that waits for nobody real": (lambda s: s["beats"][0].update(waits_for=["nobody"]), "waits for nobody, who isn't in that scene"),
    "a rate that reads nothing": (lambda s: s["rates"].append({"id": "r", "when": "gone", "what": "x", "amount": 1}), "no state called 'gone'"),
    "a stage that needs nothing real": (lambda s: s["play"][0].update(needs=[{"stage": 1, "until": "gone"}]), "no state called 'gone'"),
    "closing a question nobody asks": (lambda s: s.head.update(closes=[{"when": "seen:K1", "offers": ["o_barn"]}]), "closes no offer called o_barn"),
    "closing the talk of no earlier stretch": (lambda s: s.head.update(closes=[{"when": "seen:K1", "talk": ["i-1"]}]), "closes the talk of i-1, which isn't an earlier stretch"),
    "a rule fixed on nothing": (lambda s: s["states"].append({"id": "x", "kind": "flag", "rule": [], "fixed": "gone"}), "no state called 'gone'"),
    "fixed with no rule": (lambda s: s["states"].append({"id": "x", "kind": "flag", "fixed": "always"}), "x is fixed and has no rule"),
    "closing a card on nothing": (lambda s: s.head.update(closes=[{"when": "gone", "cards": ["bay"]}]), "closes: no state called 'gone'"),
    "work that can run out": (lambda s: s["play"][0].update(work_hh=[{"when": "seen:K1", "work_hh": 1}]), "no work_hh that always fit"),
    "a skill read from nowhere": (lambda s: s["play"][0].update(skill=[{"when": "gone", "skill": "mining"}, {"when": "always", "skill": "none"}]), "no state called 'gone'"),
    "a card that lands at noon": (lambda s: s["play"][0].update(lands="noon"), "lands can't be 'noon'"),
    "a heat nobody knows": (lambda s: s["play"][0].update(heat="low"), "heat can't be 'low'"),
    "a street that isn't warm": (lambda s: s["play"][0].update(street="mill"), "street can't be 'mill'"),
    "a card that starts again on nothing": (lambda s: s["play"][0].update(again="gone"), "no state called 'gone'"),
    "a card that takes over none": (lambda s: s["play"][0].update(takes_over=[{"when": "always", "card": "barn"}]), "takes over no card: barn"),
    "paid at a stage it hasn't got": (lambda s: s["play"][0].update(pays=[{"what": "x", "amount": 1, "stage": 99}]), "pays at stage 99"),
    "places filled from no crew": (lambda s: s["play"][0].update(who={"slots": 1, "from": [], "if_empty": [], "fill": "mill"}), "fills its places from no crew: mill"),
    "a party that goes on from no card": (lambda s: s["play"][0].update(who={"slots": 1, "from": [], "if_empty": [], "party_of": ["mill"]}), "goes on from no card: mill"),
    "an older card held on nothing": (lambda s: s["play"][0].update(who={"slots": 1, "from": [], "if_empty": [], "party_of": ["bay"], "held": "gone"}), "no state called 'gone'"),
    "no older card to hold": (lambda s: s["play"][0].update(who={"slots": 1, "from": [], "if_empty": [], "held": "always"}), "holds an older card, and goes on from none"),
    "somebody along on nothing": (lambda s: s["play"][0].update(who={"slots": 1, "from": [], "if_empty": [], "with": [{"person": "lucy", "when": "gone"}]}), "no state called 'gone'"),
    "hours that can run out": (lambda s: s["play"][0].update(hours_out=[{"when": "seen:K1", "hours": 1}]), "no hours that always fit"),
    "an answer that counts as maybe": (lambda s: s["offers"][0]["answers"][0].update(counts="maybe"), "can't count as maybe"),
    "a pick that isn't one": (lambda s: s["offers"][0].update(pick="yes"), "pick can only be true"),
    "a card with no label": (lambda s: without(s, "card:bay"), "has no label"),
    "screen words nobody wrote": (lambda s: s["screen"][0].update(lines=["screen_fog"]), "no line screen_fog"),
    "an outcome nobody tells": (lambda s: s["play"][0].update(outcomes=[{"id": "fell", "odds": 1, "sets": {}}]), "nobody tells fell"),
    "a best outcome that is a worst one": (lambda s: s["play"][0].update(outcomes=[{"id": "fell", "odds": 1, "sets": {}, "worst": True}]),
                                           "its first outcome is the best"),
    "a worst outcome beside one that harms": (lambda s: s["play"][0].update(outcomes=[{"id": "won", "odds": 1, "sets": {}}, {"id": "lost", "odds": 1, "sets": {}, "worst": True},
                                                                                    {"id": "fell", "odds": 1, "sets": {}, "harms": True}]), "hurts nobody isn't a worst one"),
    "an outcome with nothing to roll": (lambda s: s["play"][0].update(outcomes=[{"id": "fell", "odds": None, "sets": {}}]), "no odds to roll"),
    "odds that can run out": (lambda s: s["play"][0].update(outcomes=[{"id": "fell", "odds": [{"when": "seen:K1", "odds": 1}], "sets": {}}]),
                              "no odds that always fit"),
    "odds known from nowhere": (lambda s: s["play"][0].update(odds_known="seen:K99"), "no seen called 'K99'"),
    "left out for nothing": (lambda s: s["play"][0].update(who={"slots": 1, "from": ["lucy"], "if_empty": [], "leaves_out": [
        {"person": "lucy", "when": "seen:K99"}]}), "no seen called 'K99'"),
    "a price that can run out": (lambda s: s["play"][0].update(inputs=[{"when": "seen:K1", "inputs": {"stones": 1}}]), "no inputs that always fit"),
    "a price read from nowhere": (lambda s: s["play"][0].update(inputs=[{"when": "seen:K99", "inputs": {}}, {"when": "always", "inputs": {}}]),
                                  "no seen called 'K99'"),
    "a cost that can run out": (lambda s: s["offers"][0]["answers"][0].update(cost=[{"when": "seen:K1", "cost": {"stones": 1}}]),
                                "no cost that always fits"),
    "a cost read from nowhere": (lambda s: s["offers"][0]["answers"][0].update(cost=[{"when": "seen:K99", "cost": {}}, {"when": "always", "cost": {}}]),
                                 "no seen called 'K99'"),
    "waits on nothing": (lambda s: s["play"][0].update(who={"slots": 1, "from": ["lucy"], "if_empty": ["lucy"], "waits": "seen:K99"}),
                         "no seen called 'K99'"),
    "places that can run out": (lambda s: s["play"][0].update(who={"slots": [{"when": "seen:K1", "slots": 2}], "from": ["lucy"], "if_empty": []}),
                                "no slots that always fit"),
    "greyed by nothing": (lambda s: s["offers"][0]["answers"][0].update(grey=[{"when": "seen:K99", "line": "K1.1"}]), "no seen called 'K99'"),
    "a grey line nobody wrote": (lambda s: s["offers"][0]["answers"][0].update(grey=[{"when": "always", "line": "K77"}]), "no line K77"),
    "a setting no state has": (lambda s: s["play"][0].update(setting={"state": "o_stay", "values": ["roof"]}), "its setting sets o_stay=roof"),
    "a setting with no value that always fits": (
        lambda s: s["play"][0].update(setting={"state": "o_stay", "values": [{"when": "o_stay=room", "values": ["room"]}]}),
        "no values that always fit",
    ),
    "a second setting no state has": (
        lambda s: s["play"][0].update(setting=[{"state": "o_stay", "values": ["room"]}, {"state": "o_stay", "values": ["roof"]}]),
        "its setting sets o_stay=roof",
    ),
    "asked again on nothing": (lambda s: s["offers"][0].update(again="seen:K99"), "no seen called 'K99'"),
}


def test_the_sheets_are_sound() -> None:
    assert check.problems(load(ROOT)) == []


@pytest.mark.parametrize("name", PLANTS)
def test_a_planted_fault_is_found(name: str) -> None:
    plant, says = PLANTS[name]
    sheet = copy.deepcopy(SHEETS[0])
    plant(sheet)
    found = check.problems([sheet])
    assert any(says in p for p in found), (name, found)


def test_a_choice_can_be_cleared() -> None:
    sheets = copy.deepcopy(SHEETS)
    sheets[0]["beats"][0]["sets"].update(o_stay=None)
    assert check.problems(sheets) == []
    run = Run(states={"o_stay": "room"})
    run.put({"o_stay": None})
    assert conditions.parse("!o_stay").holds(run)


def test_a_line_that_can_never_play_is_reported() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    line(sheet, "chatter.3").update(when="o_stay=no & o_stay=room")
    assert any("nobody ever met line chatter.3" in x for x in walk.coverage([sheet], 60))


def test_random_players_move_a_cards_setting() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["states"].append({"id": "pay", "kind": "choice", "values": ["low", "high"], "start": "low", "about": "Pay."})
    line(sheet, "chatter.3").update(when="pay=high")
    unmet = "nobody ever met line chatter.3 "
    assert any(unmet in x for x in walk.coverage([sheet], 60))
    sheet["play"][0]["setting"] = {"state": "pay", "values": ["low", "high"]}
    assert not any(unmet in x for x in walk.coverage([sheet], 60))
    sheet["play"][0]["setting"] = {"state": "pay", "values": [{"when": "always", "values": ["low"]}, {"when": "always", "values": ["high"]}]}
    assert any(unmet in x for x in walk.coverage([sheet], 60))


def second_act() -> Sheet:
    """An act whose one scene waits for the first act's end."""
    later = copy.deepcopy(SHEETS[0])
    ends = later.head["ends"]
    later.id, later.head = "ii-1", {**later.head, "opens": ends, "ends": "seen:later"}
    beat: Record = {**later["beats"][0], "id": "later", "when": ends, "lands": "visit", "sets": {}}
    words = {**line(later, "K1.1"), "id": "later.1", "in": "later", "when": "always", "text": "Act two.", "from": "new"}
    card = {**later["play"][0], "id": "later_card", "when": "never_met", "stages": 1}
    later.records = {k: [] for k in later.records} | {"beats": [beat], "lines": [words], "play": [card],
                                                     "states": [{"id": "never_met", "kind": "flag", "about": "Never set."}]}
    return later


def test_an_act_is_walked_from_where_the_one_before_it_ended() -> None:
    out = walk.coverage([*SHEETS, second_act()], 20)
    assert "20 of 20 random players went from ii-1 to the end of ii-1" in out
    assert not any("later.1" in x for x in out)


def test_players_walked_in_several_processes_meet_what_they_meet_in_one() -> None:
    assert walk.coverage([*SHEETS, second_act()], 20, jobs=3) == walk.coverage([*SHEETS, second_act()], 20)


def test_a_walked_act_is_kept_until_something_it_depends_on_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    walked: list[str] = []
    real = walk.walk

    def counted(sheets: list[Sheet], seed: int, run: Run | None = None, act: list[Sheet] | None = None) -> Run:
        walked.append((act or sheets)[0].id)
        return real(sheets, seed, run, act)

    monkeypatch.setattr(walk, "walk", counted)
    first, second = copy.deepcopy(SHEETS[0]), second_act()
    before = walk.coverage([first, second], 4, tmp_path)
    assert walk.coverage([first, second], 4, tmp_path) == before and walked == ["i-1"] * 4 + ["ii-1"] * 4
    walked.clear()
    line(second, "later.1")["text"] = "Act two, reworded."
    walk.coverage([first, second], 4, tmp_path)
    assert walked == ["ii-1"] * 4
    walked.clear()
    line(first, "K1.1")["text"] += " Again."
    walk.coverage([first, second], 4, tmp_path)
    assert walked == ["i-1"] * 4 + ["ii-1"] * 4


@pytest.mark.parametrize(("text", "want"), [
    ("always", True), ("a", True), ("!a", False), ("n>=3", True), ("n<3", False), ("c=x|c=y", True), ("!(a&n<3)", True),
    ("c!=x", False), ("missing", False), ("!missing & (c=y | n>2)", True), ("days:K1>=2", True), ("days:K1>=3", False),
    ("sign:K1>=1", True), ("sign:K1>=2", False), ("sign:K2>=0", False), ("days:K2>=0", False), ("sent:walk=davy", True), ("sent:walk=nest", False), ("sent:walk!=nest", True),
    ("party:walk>=1", True), ("party:walk>=2", False), ("party:hunt>=1", False),
    ("begun:walk", True), ("done:walk", False), ("begun:half", True), ("done:half", False), ("begun:hunt", False),
])
def test_conditions(text: str, want: bool) -> None:
    run = Run(states={"a": True, "n": 3, "c": "x"}, at={"K1": (1.0, 1)}, day=3.5, sent={"walk": ["davy"]}, stages={"half": 1}, full={"half": 2})
    assert conditions.parse(text).holds(run) is want


@pytest.mark.parametrize("text", ["", "a &", "(a", "a b", "near:a", "n>=x", "stage:a", "days:a=3"])
def test_bad_conditions_are_refused(text: str) -> None:
    with pytest.raises(conditions.BadCondition):
        conditions.parse(text)


def test_a_beat_waits_while_its_own_when_holds_and_it_has_not_played() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["states"].append({"id": "called", "kind": "flag", "about": "Somebody called."})
    sheet["beats"].append({**sheet["beats"][0], "id": "late", "when": "called"})
    run = Run()
    Table([sheet], run)
    assert not run.value("waits", "late")
    run.states["called"] = True
    assert run.value("waits", "late")
    run.seen.append("late")
    assert not run.value("waits", "late")


def test_a_question_is_left_a_day_after_it_was_seen() -> None:
    run = Run()
    for _ in range(3):
        play(run, ["walk_edge"])
    assert (run.asked, run.states["o_stay"]) == ({"o_stay": 0.5}, None)
    play(run, [])
    assert run.states["o_stay"] == "left"


@pytest.mark.parametrize("away", [0, 5])
def test_a_question_that_cannot_wait_is_left_at_the_next_visit(away: int) -> None:
    sheets = copy.deepcopy(SHEETS)
    next(o for o in sheets[0]["offers"] if o["id"] == "o_stay")["left"]["soon"] = True
    run = Run()
    while "o_stay" not in run.asked:
        play(run, ["walk_edge"], sheets=sheets)
    assert run.states.get("o_stay") is None
    play(run, [], away, sheets=sheets)
    assert run.states["o_stay"] == "left"


def asked_o_stay(also: str) -> tuple[Run, list[Sheet]]:
    """A run with o_stay just asked, where its `when` wants `also` as well."""
    sheets = copy.deepcopy(SHEETS)
    offer = next(o for o in sheets[0]["offers"] if o["id"] == "o_stay")
    offer["when"] = f"({offer['when']}) & {also}"
    run = Run()
    while "o_stay" not in run.asked:
        play(run, ["walk_edge"], sheets=sheets)
    return run, sheets


def test_a_question_that_has_gone_off_the_screen_is_not_left() -> None:
    run, sheets = asked_o_stay("!gone")
    run.states["gone"] = True
    for _ in range(4):
        play(run, [], sheets=sheets)
    assert run.states["o_stay"] is None and "o_stay" not in run.asked
    run.states["gone"] = False
    play(run, [], sheets=sheets)
    assert run.asked["o_stay"] == run.day


def test_another_question_opening_does_not_take_one_off_the_screen() -> None:
    run, sheets = asked_o_stay("!crowded")
    run.rules["crowded"] = [{"when": "open:o_other", "value": True}]
    run.asked["o_other"] = run.day
    play(run, [], sheets=sheets)
    assert "o_stay" in run.asked
    for _ in range(3):
        play(run, [], sheets=sheets)
    assert run.states["o_stay"] == "left"


def test_a_question_settled_by_another_answer_goes_from_the_screen() -> None:
    run = Run()
    while "o_stay" not in run.asked:
        play(run, ["walk_edge"])
    run.states["o_stay"] = "room"
    for _ in range(4):
        play(run, [])
    assert run.states["o_stay"] == "room" and "o_stay" not in run.asked


def test_being_away_leaves_nothing_and_brings_the_coming_home_scene() -> None:
    run = Run()
    play(run, ["walk_edge"])
    play(run, [])
    page = play(run, [], away=5)
    assert "worked five days" in page and "waiting to hear where he can sleep" in page
    assert run.states["o_stay"] is None


def test_a_scene_opened_by_another_waits_for_the_next_visit() -> None:
    run = Run()
    play(run, ["walk_edge"])
    assert run.seen == ["K1"]
    play(run, [])
    assert run.seen == ["K1", "SL1", "K5"]


def test_the_heap_can_run_out_and_the_builds_then_wait_for_the_stream() -> None:
    run = Run()
    builds = [c for c in ALL if c != "stream_bed"]
    for _ in range(12):
        play(run, builds)
        if "o_bank" in run.asked:
            play(run, builds, o_bank="hers")
    assert run.states["heap"] == 0
    carried = {"clay_hearth": 30, "larder_floor": 48, "rack_roof": 24, "watch_fire": 36}
    assert sum(n * run.stages.get(c, 0) for c, n in carried.items()) <= 264
    unbuilt = [c for c in carried if not run.value("done", c)]
    assert unbuilt
    for _ in range(4):
        play(run, ["stream_bed", *builds])
    assert all(run.value("done", c) for c in carried)


def test_an_answer_can_be_changed_and_the_first_is_remembered() -> None:
    run = Run()
    play(run, ["walk_edge"])
    play(run, [])
    play(run, [], o_stay="room")
    page = play(run, [], o_stay="bay")
    assert (run.states["o_stay"], run.states["martin_sleeps"]) == ("room", "bay")
    assert "The blanket goes out to the gap" in page
    assert "CAN STILL CHANGE o_stay\n  Now: Move Martin out to a bay by the gap" in page
    assert "as before: o_stay" in play(run, [])


def test_the_answer_shown_as_standing_is_one_this_player_could_pick() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    stay = sheet["offers"][0]
    for answers in (stay["answers"], stay["change"]["answers"]):
        bay = next(a for a in answers if a["id"] == "bay")
        answers.insert(0, {**bay, "id": "other", "when": "seen:B5", "card": ["btn_stay_no", "card_stay_no"]})
    run = Run()
    play(run, ["walk_edge"], sheets=[sheet])
    play(run, [], sheets=[sheet])
    play(run, [], sheets=[sheet], o_stay="room")
    page = play(run, [], sheets=[sheet], o_stay="bay")
    assert "Now: Move Martin out to a bay by the gap" in page


def asked_twice() -> list[Sheet]:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["offers"][0]["again"] = "days:o_stay>=2"
    return [sheet]


def test_a_later_stretch_closes_an_older_question_its_changes_and_a_card() -> None:
    first, later = copy.deepcopy(SHEETS[0]), copy.deepcopy(SHEETS[0])
    offer, card = first["offers"][0], first["play"][0]
    offer.update(when="always")
    card.update(when="always")
    offer["change"] = {"until": "always", "answers": [offer["answers"][0]]}
    later.head = {"opens": "always", "ends": "seen:K99", "closes": [{"when": "seen:K98", "offers": [offer["id"]], "cards": [card["id"]]}]}
    later.records = {k: [] for k in later.records}
    answered = {offer["id"]: offer["answers"][1]["id"]}
    for seen, there in (([], True), (["K98"], False)):
        fresh, changing = Table([first, later], Run(seen=seen)), Table([first, later], Run(seen=seen, states=dict(answered)))
        fresh.ask()
        changing.ask()
        assert (offer["id"] in fresh.run.asked) is there
        assert (f"CAN STILL CHANGE {offer['id']}" in "".join(changing.page)) is there
        assert (card["id"] in [c["id"] for c in fresh.cards()]) is there


@pytest.mark.parametrize(("seen", "met"), [([], ["old", "new"]), (["K98"], ["new"])])
def test_a_later_stretch_ends_an_older_ones_daily_talk(seen: list[str], met: list[str]) -> None:
    first, later = copy.deepcopy(SHEETS[0]), copy.deepcopy(SHEETS[0])
    later.id = "i-2"
    later.records = {k: [] for k in later.records}
    first["lines"][:] = [x for x in first["lines"] if x["in"] != "journal"] + [words("old", "journal", "journal")]
    later["lines"].append(words("new", "journal", "journal") | {"seq": 2})
    later.head = {"opens": "always", "ends": "seen:K99", "closes": [{"when": "seen:K98", "talk": ["i-1"]}]}
    assert [x["id"] for x in Table([first, later], Run(seen=seen)).slot("journal")] == met


def test_a_fixed_rule_keeps_what_it_gave_when_its_condition_first_held() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    both = [{"when": "bar=full", "value": "in"}, {"when": "always", "value": "out"}]
    sheet["states"].extend([{"id": "bar", "kind": "choice", "start": "short"}, {"id": "held", "kind": "flag"},
                            {"id": "moving", "kind": "choice", "rule": both}, {"id": "place", "kind": "choice", "rule": both, "fixed": "held"}])
    run = Run()
    run.add([sheet])
    assert run.value("state", "place") == "out"
    run.put({"bar": "full"})
    assert run.value("state", "place") == "in"
    run.put({"held": True})
    run.put({"bar": "short"})
    assert (run.value("state", "place"), run.value("state", "moving")) == ("in", "out")


def test_a_question_comes_back_once_and_going_past_it_changes_nothing() -> None:
    run, sheets = Run(), asked_twice()
    play(run, ["walk_edge"], sheets=sheets)
    play(run, [], sheets=sheets)
    play(run, [], sheets=sheets, o_stay="room")
    asked: list[bool] = []
    for _ in range(12):
        asked.append("QUESTION o_stay" in play(run, [], sheets=sheets))
    assert asked.count(True) == 2 and not any(asked[-6:])
    assert run.states["o_stay"] == "room"


def test_a_question_that_comes_back_can_be_answered_the_other_way() -> None:
    run, sheets = Run(), asked_twice()
    play(run, ["walk_edge"], sheets=sheets)
    play(run, [], sheets=sheets)
    play(run, [], sheets=sheets, o_stay="room")
    while "o_stay" not in run.asked:
        play(run, [], sheets=sheets)
    assert run.states["o_stay"] == "room"
    play(run, [], sheets=sheets, o_stay="no")
    assert run.states["o_stay"] == "no"


def test_a_job_shows_its_odds_only_once_they_are_known() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["play"][0].update(who={"slots": 1, "from": ["lucy", "martin"], "if_empty": ["lucy"]}, odds_known="seen:K1",
                            outcomes=[{"id": "knocked_down", "odds": 1, "sets": {}}, {"id": "won", "odds": 3, "sets": {}}])
    run = Run()
    page = play(run, [], sheets=[sheet])
    assert "Up to 1 can go, from: lucy, martin. Nobody knows the odds." in page and "Odds:" not in page
    with pytest.raises(SystemExit):
        sheet["play"][0]["who"].update(slots=2, least=2)
        Table([sheet], run).send("walk_edge", ["lucy"])
    run.seen.append("K1")
    assert "Odds: knocked down 25%, won 75%." in play(run, [], sheets=[sheet])


def test_only_somebody_named_may_go_alone_where_two_are_needed() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["play"][0].update(who={"slots": 2, "least": 2, "alone": ["lucy"], "from": ["lucy", "martin"], "if_empty": []})
    table = Table([sheet], Run())
    assert table.parties(sheet["play"][0]) == [("lucy",), ("lucy", "martin")]
    with pytest.raises(SystemExit):
        table.send("walk_edge", ["martin"])
    table.send("walk_edge", ["lucy"])
    assert table.run.sent["walk_edge"] == ["lucy"]


def test_a_job_leaves_out_whoever_cannot_go() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["play"][0].update(who={"slots": 1, "from": ["lucy", "martin"], "if_empty": ["lucy", "martin"],
                                 "leaves_out": [{"person": "lucy", "when": "seen:K1"}]},
                            outcomes=[{"id": "won", "odds": 1, "sets": {}}])
    run = Run(seen=["K1"])
    with pytest.raises(SystemExit):
        Table([sheet], run).send("walk_edge", ["lucy"])
    assert "from: martin." in play(run, [], sheets=[sheet])
    play(run, ["walk_edge"], sheets=[sheet])
    assert run.sent["walk_edge"] == ["martin"]


def test_a_scene_can_undo_a_finished_card() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    next(b for b in sheet["beats"] if b["id"] == "SL1")["reopens"] = [{"when": "always", "card": "walk_edge"}]
    run = Run()
    play(run, ["walk_edge"], sheets=[sheet])
    assert run.value("done", "walk_edge")
    play(run, [], sheets=[sheet])
    assert "SL1" in run.seen and not run.value("done", "walk_edge")


def test_a_job_shows_the_odds_of_each_party_that_could_go() -> None:
    """A hurt to somebody who isn't on the job yet is still part of what the player is told before choosing."""
    sheet = copy.deepcopy(SHEETS[0])
    hurt: list[Record] = [{"id": f"{p}_hurt", "when": f"sent:{ALL[0]}={p}", "odds": 0.3, "sets": {}} for p in ("player", "martin")]
    sheet["play"][0].update(who={"slots": 1, "from": ["player", "martin", "lucy"], "if_empty": ["lucy"]},
                            outcomes=[{"id": "won", "odds": 0.7, "sets": {}}, *hurt])
    run = Run()
    assert "Odds: You: won 70%, player hurt 30%; Martin: won 70%, martin hurt 30%; Lucy: won 100%." in play(run, [], sheets=[sheet])
    assert ALL[0] not in run.sent


def test_a_job_shows_the_odds_of_each_number_that_could_go() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["play"][0].update(who={"slots": 3, "from": ["player", "martin", "lucy"], "if_empty": []},
                            outcomes=[{"id": "won", "odds": [{"when": f"party:{ALL[0]}>=3", "odds": 3}, {"when": "always", "odds": 1}], "sets": {}},
                                      {"id": "lost", "odds": 1, "sets": {}}])
    assert "Odds: 1 or 2 going: won 50%, lost 50%; 3 going: won 75%, lost 25%." in play(Run(), [], sheets=[sheet])


def test_a_stage_waits_for_what_it_needs_and_says_so() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    card = sheet["play"][0]
    card.update(stages=2, inputs={}, work_hh=1, needs=[{"stage": 2, "until": "open_now"}])
    sheet["states"].append({"id": "open_now", "kind": "flag", "about": ""})
    run = Run()
    table = Table([sheet], run)
    run.stages[card["id"]] = 1
    assert table.needs(card) and table.stops(card)
    run.states["open_now"] = True
    assert not table.needs(card)


def test_odds_can_follow_the_story() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["play"][0].update(outcomes=[{"id": "won", "odds": [{"when": "seen:K1", "odds": 9}, {"when": "always", "odds": 1}], "sets": {}},
                                      {"id": "lost", "odds": 1, "sets": {}}])
    run = Run()
    assert "won 50%, lost 50%" in play(run, [], sheets=[sheet])
    run.seen.append("K1")
    assert "won 90%, lost 10%" in play(run, [], sheets=[sheet])


def test_a_later_stretch_replaces_only_the_coming_home_lines_it_writes() -> None:
    later = copy.deepcopy(SHEETS[0])
    later.id, later.head = "i-2", {**later.head, "opens": "always"}
    waiting = {**line(later, "goal.1"), "id": "later_wait", "in": "return", "seq": 3, "when": "always", "text": "The fog is in."}
    later.records = {k: [] for k in later.records} | {"lines": [waiting]}
    page = play(Run(), [], away=5, sheets=[*SHEETS, later])
    assert "worked five days" in page and "The fog is in." in page and "walk round the outside" not in page


def test_a_speaker_is_called_what_the_latest_stretch_calls_them() -> None:
    first, later = copy.deepcopy(SHEETS[0]), copy.deepcopy(SHEETS[0])
    later.id, later.head = "i-2", {**later.head, "opens": "always"}
    lucy = {"person": "lucy", "when": "always", "day": None, "night": None, "job": None, "sprite": None}
    first.records = {**first.records, "people": [{**lucy, "name": "The woman"}]}
    later.records = {k: [] for k in later.records} | {"people": [{**lucy, "name": "Lucy"}]}
    assert 'The woman: "' in play(Run(), ["walk_edge"], sheets=[first])
    page = play(Run(), ["walk_edge"], sheets=[first, later])
    assert 'Lucy: "' in page and "The woman" not in page


def test_a_later_stretch_takes_over_the_goal() -> None:
    later = copy.deepcopy(SHEETS[0])
    later.id, later.head = "i-2", {**later.head, "opens": "seen:K1", "ends": "seen:B5"}
    goal = {**line(later, "goal.1"), "id": "later_goal", "when": "always", "text": "A later goal."}
    later.records = {k: [] for k in later.records} | {"lines": [goal]}
    run = Run()
    assert "A later goal." not in play(run, [], sheets=[*SHEETS, later])
    play(run, ["walk_edge"], sheets=[*SHEETS, later])
    assert "GOAL  A later goal." in play(run, [], sheets=[*SHEETS, later])


def test_numbers_are_spoken_as_words() -> None:
    assert [spoken(n) for n in (0, 12, 20, 24, 61, 120)] == ["no", "twelve", "twenty", "twenty-four", "sixty-one", "120"]


def test_a_state_that_hushes_stops_the_towns_daily_talk() -> None:
    def daily(hushes: bool) -> str:
        sheet = copy.deepcopy(SHEETS[0])
        plain = {**line(sheet, "goal.1"), "when": "always"}
        for where in ("chatter", "nag", "journal", "screen", "return"):
            without(sheet, where)
        sheet["lines"].extend({**plain, "id": f"x_{where}_{seq}", "in": where, "seq": seq, "text": f"Now {where} {seq} speaks."}
                              for where, seq in (("chatter", 900), ("nag", 900), ("journal", 900), ("screen", 900), ("return", 1), ("return", 3)))
        sheet["states"].append({"id": "out", "kind": "flag", "start": True, "about": "x", **({"hushes": True} if hushes else {})})
        run = Run()
        return play(run, [], 4, [sheet]) + play(run, [], 0, [sheet])
    spoken_now, hushed = daily(False), daily(True)
    assert all(f"{x} speaks." in spoken_now for x in ("return 1", "return 3", "journal 900", "screen 900"))
    assert "return 3 speaks." in hushed
    assert not any(f"{x} speaks." in hushed for x in ("return 1", "chatter 900", "nag 900", "journal 900", "screen 900"))


def test_a_raid_line_is_allowed_and_never_expected_in_a_play() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet["lines"].append({**line(sheet, "goal.1"), "id": "raid.1", "in": "raid", "seq": 1, "when": "always", "text": "They took the wood."})
    assert not any("raid" in x for x in [*check.problems([sheet]), *walk.coverage([sheet], 5)])


JOB = ALL[0]
"""A real card, so it has its label."""


def test_a_job_that_waits_goes_only_when_somebody_is_sent_or_the_wait_ends() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    job = {**sheet["play"][0], "when": "always", "stages": 1, "inputs": {}, "work_hh": 1,
           "who": {"slots": 1, "from": ["lucy", "player"], "if_empty": ["lucy"], "waits": "!seen:K1"}}
    sheet.records["play"] = [job, *sheet["play"][1:]]
    sent, left = Run(), Run()
    play(left, [JOB], sheets=[sheet])
    assert left.value("done", JOB) is False
    table = Table([sheet], sent)
    table.send(JOB, ["player"])
    table.visit([JOB])
    assert sent.value("done", JOB) and sent.sent[JOB] == ["player"]
    left.seen.append("K1")
    play(left, [JOB], sheets=[sheet])
    assert left.value("done", JOB) and left.sent[JOB] == ["lucy"]


def test_a_scene_waits_for_somebody_silent_who_is_out_on_a_job() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    job = {**sheet["play"][0], "when": "always", "stages": 2, "inputs": {}, "work_hh": 1, "who": {"slots": 1, "from": ["lucy"], "if_empty": ["lucy"]}}
    sheet.records["play"] = [job]
    sheet["beats"][0].update(when="always", lands="visit", waits_for=["lucy"])
    run = Run()
    table = Table([sheet], run)
    table.send(JOB, ["lucy"])
    table.visit([JOB])
    assert sheet["beats"][0]["id"] not in run.seen
    play(run, [JOB], sheets=[sheet])
    assert run.value("done", JOB) and sheet["beats"][0]["id"] in run.seen


def test_a_job_somebody_was_sent_on_goes_before_the_towns_other_work() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    card: Record = {**sheet["play"][0], "when": "always", "stages": 1, "inputs": {}, "work_hh": 12, "who": "anyone"}
    sheet.records["play"] = [{**card, "id": "barn"}, {**card, "who": {"slots": 1, "from": ["lucy"], "if_empty": ["lucy"]}}]
    nobody, sent = Table([sheet], Run()), Table([sheet], Run())
    sent.send(JOB, ["lucy"])
    for table in (nobody, sent):
        table.work(["barn", JOB], 12)
    assert (nobody.built, sent.built) == (["barn"], [JOB])
    unnamed = Table([sheet], Run(sent={JOB: ["lucy"]}))
    unnamed.work(["barn"], 12)
    assert unnamed.built == [JOB]


def test_a_card_with_no_stages_does_its_marks_every_time() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet.records["play"] = [{**sheet["play"][0], "when": "always", "stages": None, "inputs": {}, "work_hh": 1, "who": "anyone",
                              "marks": [{"when": "always", "sets": {"laid": "+1"}}]}]
    run = Run()
    table = Table([sheet], run)
    for _ in range(3):
        table.work([JOB], 12)
    assert run.states["laid"] == 3


def test_a_reopened_job_has_nobody_sent() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet.records["play"] = [{**sheet["play"][0], "when": "always", "stages": 1, "inputs": {}, "work_hh": 1,
                              "who": {"slots": 1, "from": ["lucy"], "if_empty": ["lucy"]}}]
    sheet.records["beats"] = [{**sheet["beats"][0], "when": f"done:{JOB}", "lands": "visit", "reopens": [{"when": "always", "card": JOB}]}]
    run = Run()
    play(run, [JOB], sheets=[sheet])
    assert run.value("done", JOB) is False and JOB not in run.sent


def test_the_town_sends_no_more_people_than_a_job_has_slots() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet.records["play"] = [{**sheet["play"][0], "when": "always", "stages": 1, "inputs": {}, "work_hh": 1,
                              "who": {"slots": 1, "from": ["lucy", "player"], "if_empty": ["player", "lucy"]}}]
    run = Run()
    play(run, [JOB], sheets=[sheet])
    assert run.sent[JOB] == ["player"]


def test_a_job_opens_another_place_when_its_condition_holds() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    slots: list[Record] = [{"when": "seen:K99", "slots": 2}, {"when": "always", "slots": 1}]
    sheet["play"][0].update(who={"slots": slots, "from": ["lucy", "martin"], "if_empty": ["lucy", "martin"], "waits": "always"})
    run = Run()
    assert "Up to 1 can go" in play(run, [], sheets=[sheet])
    with pytest.raises(SystemExit):
        Table([sheet], run).send(ALL[0], ["lucy", "martin"])
    run.seen.append("K99")
    assert "Up to 2 can go" in play(run, [], sheets=[sheet])
    Table([sheet], run).send(ALL[0], ["lucy", "martin"])
    assert run.sent[ALL[0]] == ["lucy", "martin"]


def test_an_answer_is_greyed_for_some_and_hidden_from_the_rest() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    offer = sheet["offers"][0]
    told = offer["told"]
    offer.update(when="always")
    offer["answers"][0].update(when="seen:K99", grey=[{"when": "seen:K98", "line": told}])
    shown = "(not now)"
    assert shown not in play(Run(), [], sheets=[sheet])
    assert shown in play(Run(seen=["K98"]), [], sheets=[sheet])
    assert shown not in play(Run(seen=["K98", "K99"]), [], sheets=[sheet])


def test_a_grey_line_shows_only_in_place_of_an_answer_that_cant_be_picked() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    offer = sheet["offers"][0]
    line = {"id": "grey_test", "in": "card:" + offer["id"], "seq": 99, "who": "telling", "when": "always", "text": "Nobody can."}
    sheet["lines"].append(line)
    offer.update(when="always")
    offer["answers"][0].update(when="seen:K99", grey="grey_test")
    assert play(Run(), [], sheets=[sheet]).count("Nobody can.") == 1
    assert "Nobody can." not in play(Run(seen=["K99"]), [], sheets=[sheet])


def test_an_answer_that_isnt_on_screen_shows_no_button_or_card() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    offer = sheet["offers"][0]
    label = {"id": "btn_test", "in": "card:" + offer["id"], "seq": 99, "who": "telling", "when": "always", "text": "Ask somebody."}
    sheet["lines"].append(label)
    offer.update(when="always")
    offer["answers"].append({**offer["answers"][0], "id": "somebody", "when": "seen:K99", "card": ["btn_test"]})
    assert "Ask somebody." not in play(Run(), [], sheets=[sheet])
    assert "Ask somebody." in play(Run(seen=["K99"]), [], sheets=[sheet])


def test_a_price_follows_its_condition() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    sheet.records["play"] = [{**sheet["play"][0], "when": "always", "stages": 1, "work_hh": 500,
                              "inputs": [{"when": "seen:K99", "inputs": {"poles": 2}}, {"when": "always", "inputs": {"poles": 16}}]}]
    run = Run()
    assert "takes 16 poles" in play(run, [], sheets=[sheet])
    run.seen.append("K99")
    assert "takes 2 poles" in play(run, [], sheets=[sheet])


def test_a_cost_follows_its_condition() -> None:
    sheet = copy.deepcopy(SHEETS[0])
    offer = sheet["offers"][0]
    answer = offer["answers"][0]
    answer["cost"] = [{"when": "seen:K99", "cost": {"dust": 60}}, {"when": "always", "cost": {"dust": 30}}]
    source = f"cost:{offer['id']}.{answer['id']}.dust"
    run = Run()
    assert Table([sheet], run).filled(source) == "30"
    run.seen.append("K99")
    assert Table([sheet], run).filled(source) == "60"


def scene(name: str, when: str = "always", **more: object) -> Record:
    return {"id": name, "when": when, "lands": "visit", "light": "day", "who": ["lucy"], "where": "x", "sets": {}, **more}


def words(name: str, where: str, who: str = "telling") -> Record:
    return {"id": name, "in": where, "seq": 1, "who": who, "when": "always", "text": f"Now {name} speaks.", "from": "new"}


def only_scenes(*beats: Record) -> Sheet:
    """The first sheet with these scenes in place of its own, each with a line."""
    sheet = copy.deepcopy(SHEETS[0])
    sheet.records["beats"] = list(beats)
    sheet["lines"].extend(words(f"{b['id']}.1", b["id"]) for b in beats)
    return sheet


def test_what_is_known_of_somebody_comes_to_their_page_once_and_again_when_it_changes() -> None:
    sheet = only_scenes(scene("a"), scene("b", "seen:a"))
    first, then = ({**words(f"known.{n}", "person:lucy"), "when": when} for n, when in (("then", "seen:b"), ("first", "seen:a")))
    sheet["lines"].extend([first, {**then, "silent": True}])
    assert not any("person:lucy" in x or "known." in x for x in check.problems([sheet]))
    run = Run()
    pages = [play(run, [], 0, [sheet]) for _ in range(3)]
    assert [("Now known.first" in p, "Now known.then" in p) for p in pages] == [(True, False), (False, True), (False, False)]
    sheet["lines"].append(words("known.nobody", "person:nobody_here"))
    assert any("known.nobody plays nowhere" in x for x in check.problems([sheet]))


def test_a_row_of_the_long_work_is_the_latest_stretchs_line_that_holds() -> None:
    sheet, later = only_scenes(scene("a"), scene("b", "seen:a")), copy.deepcopy(SHEETS[0])
    without(sheet, "long_work:dead")
    later.records.update({kind: [] for kind in later.records})
    sheet["lines"].append({**words("row.first", "long_work:dead"), "when": "seen:a", "silent": True})
    later["lines"].append({**words("row.then", "long_work:dead"), "when": "seen:b", "silent": True})
    assert not any("row." in x or "long_work" in x for x in check.problems([sheet, later]))
    run = Run()
    pages = [play(run, [], 0, [sheet, later]) for _ in range(3)]
    assert [("Now row.first" in p, "Now row.then" in p) for p in pages] == [(True, False), (False, True), (False, False)]
    sheet["lines"].append(words("row.nowhere", "long_work:nothing"))
    assert any("row.nowhere plays nowhere" in x for x in check.problems([sheet]))


def test_a_visit_with_a_scene_keeps_a_line_of_chatter_for_the_next() -> None:
    def said(ready: int) -> list[int]:
        """How many lines of chatter each of three visits says, the first of them with a scene."""
        sheet = only_scenes(scene("a"))
        without(sheet, "chatter")
        sheet["lines"].extend({**words(f"c{n}", "chatter"), "seq": 900 + n} for n in range(ready))
        run = Run()
        return [sum(f"Now c{n} speaks." in page for n in range(ready)) for page in (play(run, [], 0, [sheet]) for _ in range(3))]
    assert [said(n) for n in (1, 2, 3, 4)] == [[0, 1, 0], [1, 1, 0], [2, 1, 0], [2, 1, 1]]


def test_at_once_scenes_chain_on_one_visit_after_the_ordinary_ones() -> None:
    """Listed backwards, so each is found only by looking again; the last waits for nothing and still comes after."""
    sheet = only_scenes(scene("free", at_once=True), scene("third", "seen:second", at_once=True),
                        scene("second", "seen:first", at_once=True), scene("first", "seen:a", at_once=True),
                        scene("a"), scene("b"), scene("c"), scene("d"))
    run = Run()
    play(run, [], sheets=[sheet])
    assert run.seen == ["a", "b", "c", "free", "first", "second", "third"]


def test_at_once_scenes_are_not_the_one_scene_after_days_away() -> None:
    sheet = only_scenes(scene("a"), scene("b"), scene("next", "seen:a", at_once=True),
                        scene("unbuilt", at_once=True, lands="card:walk_edge"))
    run = Run()
    play(run, [], 5, [sheet])
    assert run.seen == ["a", "next"]


def test_an_answer_can_open_an_at_once_scene() -> None:
    sheet = only_scenes(scene("a"), scene("b"), scene("c"), scene("answered", "o_stay=room", at_once=True))
    run = Run(asked={"o_stay": 0.5})
    play(run, [], sheets=[sheet], o_stay="room")
    assert run.seen == ["a", "b", "c", "answered"]


def moods(beat: Record, *lines: Record, **state: object) -> Sheet:
    """The first sheet and one scene more, with a state it could take its lines from."""
    sheet = copy.deepcopy(SHEETS[0])
    sheet["states"].append({"id": "mood", "kind": "choice", "values": ["glad", "sorry"], "about": "x", **state})
    sheet["beats"].append(beat)
    sheet["lines"].extend(lines)
    return sheet


BOTH = (words("glad.1", "glad", "lucy"), words("sorry.1", "sorry", "lucy"))


@pytest.mark.parametrize(("value", "met"), [("glad", ["glad.1"]), ("sorry", ["sorry.1"]), (None, [])])
def test_a_scene_says_the_lines_of_a_states_value(value: str | None, met: list[str]) -> None:
    sheet = moods(scene("told", says="mood"), *BOTH, start=value)
    run = Run()
    play(run, [], sheets=[sheet])
    assert "told" in run.seen and [x for x in run.said if x in ("glad.1", "sorry.1")] == met


def test_a_scene_that_says_a_state_is_sound_and_its_lines_are_met() -> None:
    sheet = moods(scene("told", says="mood"), *BOTH, start="glad")
    assert check.problems([sheet]) == []
    unmet = walk.coverage([sheet], 20)
    assert not any("glad.1" in x for x in unmet) and any("nobody ever met line sorry.1" in x for x in unmet)


@pytest.mark.parametrize(("sheet", "says"), [
    (moods(scene("told", says="temper"), *BOTH), "says 'temper', which is no state with values"),
    (moods(scene("told", says="away"), *BOTH), "says 'away', which is no state with values"),
    (moods(scene("told", says="mood"), BOTH[0]), "beat told has no words for mood=sorry"),
    (moods(scene("told", says="mood"), *BOTH, values=["glad", "K1"]), "beat told says K1, which is a beat's own id"),
    (moods(scene("told", says="mood"), BOTH[0], words("sorry.1", "sorry", "martin")), "martin isn't in that scene"),
])
def test_a_scene_that_says_a_state_badly_is_found(sheet: Sheet, says: str) -> None:
    found = check.problems([sheet])
    assert any(says in p for p in found), found


STANDING: Record = {"id": "dig", "kind": "standing", "stages": None, "inputs": {}, "skill": "none", "takes": [], "makes": [{"what": "clay", "amount": 12}]}
CLAY: Record = {"id": "clay", "kind": "item"}


@pytest.mark.parametrize(("card", "item", "says"), [
    ({"makes": [{"what": "mud", "amount": 1}]}, {}, "no item called mud"),
    ({"makes": []}, {}, "it makes nothing"),
    ({"makes": [{"what": "clay", "amount": 0}]}, {}, "no amount of clay"),
    ({"stages": 2}, {}, "has no stages"),
    ({"skill": "juggling"}, {}, "no skill called juggling"),
    ({"pool": "i-1/r_gone"}, {}, "no rate called i-1/r_gone"),
    ({"retired_by": "seen:K99"}, {}, "no seen called 'K99'"),
    ({"out_of": "clay"}, {}, "no count called clay"),
    ({"says_left": {"when": "always", "word": "clay"}}, {}, "thins nothing"),
    ({"thins": {"bank": 24}, "says_left": {"when": "always", "word": "clay"}}, {}, "no word called clay"),
    ({"thins": {"bank": 24}, "says_left": {"when": "seen:K98", "word": "clay"}}, {}, "no seen called 'K98'"),
    ({}, {"comes_by": "job"}, "can't come by job"),
    ({}, {"id": "silver"}, "item silver: no standing card makes it"),
    ({}, {"id": "silver", "comes_by": "luck"}, "comes by luck"),
    ({}, {"id": "silver", "rounds": "off"}, "rounds off"),
])
def test_a_faulty_standing_card_or_store_is_found(card: Record, item: Record, says: str) -> None:
    def found(card: Record, items: list[Record]) -> list[str]:
        empty: dict[str, list[Record]] = {k: [] for k in SHEETS[0].records}
        return standing.problems([Sheet("i-1", {}, empty | {"play": [card]})], items, set())
    assert found(STANDING, [CLAY]) == []
    faults = found(STANDING | card, [CLAY | item] if item.get("id") is None else [CLAY, CLAY | item])
    assert any(says in f for f in faults), faults


def come_round() -> Sheet:
    """A trouble whose season is fixed when it's told, and a scene that brings it round again while `mood` is glad."""
    clears = [{"when": "mood=glad", "scene": "told", "states": ["way", "falls"]}]
    sheet = moods(scene("round", "seen:told & mood=glad & way", says="mood", repeats=True, clears=clears), *BOTH)
    sheet["beats"].insert(0, scene("told"))
    sheet["lines"].append(words("told.1", "told"))
    sheet["states"].extend([
        {"id": "way", "kind": "choice", "values": ["far", "near"], "about": "x"},
        {"id": "now", "kind": "choice", "values": ["still", "drift"], "about": "x"},
        {"id": "falls", "kind": "choice", "values": ["still", "drift"], "fixed": "seen:told", "about": "x",
         "rule": [{"when": "now=still", "value": "drift"}, {"when": "always", "value": "still"}]},
    ])
    return sheet


def test_a_scene_that_clears_starts_a_trouble_afresh_each_time_it_comes_round() -> None:
    sheet, run = come_round(), Run()
    assert check.problems([sheet]) == []
    play(run, [], sheets=[sheet])
    assert run.value("state", "falls") == "still"
    for season, falls in (("still", "drift"), ("drift", "still")):
        run.put({"way": "far", "now": season, "mood": "glad"})
        play(run, [], 4, [sheet])
        assert (run.value("state", "way"), run.value("state", "falls"), run.value("days", "told")) == (None, falls, 0)
    assert run.seen.count("round") == 2 and "told" in run.seen


@pytest.mark.parametrize(("planted", "says"), [
    ({"when": "gone"}, "no state called 'gone'"),
    ({"scene": "gone"}, "beat round clears no scene: gone"),
    ({"states": ["gone"]}, "beat round clears no state: gone"),
])
def test_a_scene_that_clears_what_isnt_there_is_found(planted: Record, says: str) -> None:
    sheet = come_round()
    sheet["beats"][-1]["clears"][0].update(planted)
    found = check.problems([sheet])
    assert any(says in p for p in found), found


def test_the_last_stretches_come_after_the_numbered_ones() -> None:
    folders = ["after-the-ending", "the-close", "v-12", "v-2", "iv-6"]
    assert sorted(folders, key=story_order) == ["iv-6", "v-2", "v-12", "the-close", "after-the-ending"]
    assert [story_order(f)[0] for f in ("v-1", "the-close", "after-the-ending")] == [5, 5, 6]


def test_work_follows_its_condition_and_none_is_done_at_once() -> None:
    sheets = copy.deepcopy(SHEETS)
    card = sheets[0]["play"][0]
    card.update(when="always", inputs={}, work_hh=[{"when": "o_stay=no", "work_hh": 0}, {"when": "always", "work_hh": 48}])
    table = Table(sheets, Run())
    assert table.cost(card) == 48
    table.run.states["o_stay"] = "no"
    assert table.cost(card) == 0


def test_a_card_that_lands_is_done_only_as_a_morning_opens() -> None:
    sheets = copy.deepcopy(SHEETS)
    card = sheets[0]["play"][0]
    card.update(when="always", inputs={}, work_hh=0, stages=1, lands="light", marks=[])
    table = Table(sheets, Run())
    table.run.day = 0.5
    table.dawn()
    table.work([card["id"]], 99)
    assert not table.run.value("done", card["id"])
    table.run.day = 1
    table.dawn()
    assert table.run.value("done", card["id"])


def test_a_crew_fills_the_places_nobody_named_can() -> None:
    table = Table(SHEETS, Run())
    party: Record = {"slots": 3, "from": ["lucy"], "if_empty": ["lucy"], "fill": "stone"}
    assert table.town_sends(party) == ["lucy", "stone hand", "stone hand"]


def test_a_card_that_takes_over_closes_the_older_one_and_keeps_its_people() -> None:
    sheets = copy.deepcopy(SHEETS)
    old, new = sheets[0]["play"][:2]
    old.update(when="always", stages=3)
    new.update(when="always", inputs={}, work_hh=99, who={"slots": 1, "from": ["lucy"], "if_empty": [], "waits": "always"},
               takes_over=[{"when": f"stage:{old['id']}>=1", "card": old["id"]}])
    table = Table(sheets, Run())
    assert old in table.cards()
    table.run.sent[old["id"]] = ["lucy"]
    table.run.stages[old["id"]] = 1
    assert old not in table.cards()
    table.work([new["id"]], 1)
    assert table.run.sent[new["id"]] == ["lucy"]


def test_a_fraction_is_read_as_the_number_it_stands_for() -> None:
    read = record('{"id": "1/3 of it", "amount": "2/3", "odds": [{"when": "always", "odds": "1/6"}], "work_hh": 0.5, "fills": {"n": {"example": "1/3"}}}')
    assert read == {"id": "1/3 of it", "amount": 2 / 3, "odds": [{"when": "always", "odds": 1 / 6}], "work_hh": 0.5, "fills": {"n": {"example": "1/3"}}}
