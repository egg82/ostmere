"""Every rate, pay, cost and gift of the sheets reaches a known target (EN3, EN4, EN5, EN93, EN95, EN127, EN128)."""
import json
from collections import Counter
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.design.conditions import Atom, Condition, Fact
from ashfall_app.design.effect_sheets import compile_effects, multiplied, unpaired
from ashfall_app.design.effects import CardTarget, Effect, Event, On, PersonTarget
from ashfall_app.design.ids import EffectId, PersonId, StateId
from ashfall_app.design.parts.walkers import Most
from ashfall_app.design.targets import exact
from ashfall_app.engine.core.ids import CardId

SHEETS = Path(__file__).resolve().parents[3] / "content/reset/sheets"
CASES = {"iv-3/ward_case": ("iv-3/lift_long", "iv-3/lift_short"), "iv-4/lens_case": ("iv-4/lens_lift",),
         "iv-5/row_case": ("iv-5/row_lift",)}


def parse(text: str) -> Condition:
    """The conditions' own parser has its own tests; here only which text was joined matters."""
    return Atom(Fact.STATE, text)


def read() -> dict[str, str]:
    return {str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in sorted(SHEETS.rglob("*.jsonl"))
            if not p.name.startswith("lines")}


@pytest.fixture(scope="module")
def files() -> dict[str, str]:
    return read()


@pytest.fixture(scope="module")
def effects(files: dict[str, str]) -> dict[EffectId, Effect]:
    made = compile_effects(files, parse)
    assert made.problems == []
    return made.effects


def test_counts_by_kind_match_the_raw_files(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    raw: Counter[tuple[str, str]] = Counter()
    for path, text in files.items():
        name = path.split("/")[-1]
        for line in text.splitlines():
            if name.startswith("rates"):
                acts = json.loads(line)["acts"]
                raw[acts["on"], acts.get("per") or "standing"] += 1
            elif name.startswith("play"):
                raw.update((p["acts"]["on"], p["acts"].get("per") or "standing") for p in json.loads(line)["pays"])
    assert sum(raw.pop(k) for k in list(raw) if k[0] == "said") > 300
    assert sum(raw.values()) > 1900
    assert sum(n for (_, per), n in raw.items() if per == "used") > 20
    ours = Counter((e.on.value, e.per.value) for i, e in effects.items()
                   if "/cost/" not in i and "/gives/" not in i and "/takes/" not in i)
    assert ours == raw


def test_every_gift_is_an_effect_or_a_move(files: dict[str, str]) -> None:
    records: list[dict[str, Any]] = [json.loads(line) for p, t in files.items()
                                     if p.split("/")[-1].startswith(("offers", "beats")) for line in t.splitlines()]
    gifts = [g for record in records for part in parts(record) for key in ("gives", "takes") for g in entries(part, key)]
    made = compile_effects(files, parse)
    assert len(made.moves) == sum(g["amount"] in ("all", "half") for g in gifts) == 3
    assert sum(("/gives/" in i or "/takes/" in i) and "/change/" not in i for i in made.effects) == len(gifts) - 3


def entries(record: dict[str, Any], key: str) -> list[dict[str, Any]]:
    found: list[Any] = record.get(key) or []
    return [v for v in found if isinstance(v, dict)]


def parts(record: dict[str, Any]) -> list[dict[str, Any]]:
    """A record, each answer under it and what it does if left. A change of answer has a test of its own."""
    found: list[Any] = [record, *(record.get("answers") or []), record.get("left")]
    return [p for p in found if isinstance(p, dict)]


def test_each_walker_is_counted_where_the_sheets_say_walker(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    raw = {f"{p.split('/')[0]}/{r['id']}" for p, t in files.items() if p.split("/")[-1].startswith("rates")
           for r in map(json.loads, t.splitlines()) if r["acts"].get("for") in ("walker", "walker_past_two")}
    assert len(raw) > 10
    assert {i for i, e in effects.items() if e.walkers} == raw
    assert [i for i, e in effects.items() if e.walkers and e.walkers.less] == ["ii-1/r_walk_eats", "iv-2/r_street_paper"]
    capped = {i: e.walkers.most for i, e in effects.items() if e.walkers and e.walkers.most}
    assert len(capped) == 6
    assert set(capped.values()) == {Most(CardId("iv-2/near_street"), 12, StateId("street_loads"))}


def test_the_meanings_with_no_field_in_acts_are_carried(effects: dict[EffectId, Effect]) -> None:
    assert effects[EffectId("v-5/r_clay_footing")].stages == (1, 2, 3)


def test_the_extra_fields_no_rate_has_yet_are_carried(files: dict[str, str]) -> None:
    rows = ({"rates": ["iii-8/r_price_sticks_each"], "floor_of": ["iii-8/r_price_sticks_some"], "floor_before": []},
            {"rates": ["v-5/r_clay_footing"], "change": "guard_wood", "instead": {"when": "always", "person": "mary"}})
    made = compile_effects({**files, "effect-fields-9.jsonl": "\n".join(map(json.dumps, rows))}, parse)
    assert made.problems == []
    floor = made.effects[EffectId("iii-8/r_price_sticks_each")].floor
    assert floor is not None and floor.of == ("iii-8/r_price_sticks_some",)
    footing = made.effects[EffectId("v-5/r_clay_footing")]
    assert footing.change == "guard_wood"
    assert footing.instead is not None and footing.instead.reaches == (PersonTarget(PersonId("mary")),)


def test_a_state_going_up_is_an_event_of_that_state(effects: dict[EffectId, Effect]) -> None:
    got = {t.of for e in effects.values() for t in e.each if isinstance(t, Event) and t.name == "game:up"}
    assert got == {"clerks_in", "water_in", "keepers_lost"}


def test_only_a_shown_number_reaches_nothing(effects: dict[EffectId, Effect]) -> None:
    assert [i for i, e in effects.items() if not e.reaches and e.on is not On.SHOWN] == []


def test_what_acts_on_a_crossing_reaches_every_crossing_card(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    cards = [(p.split("/")[0], json.loads(line)) for p, t in files.items() if p.split("/")[-1].startswith("play")
             for line in t.splitlines()]
    crossing = {f"{s}/{c['id']}": c for s, c in cards if c.get("crosses")}
    assert len(crossing) > 50
    each = {t.card for t in effects[EffectId("iv-3/r_route_long")].each if isinstance(t, CardTarget)}
    assert each == set(crossing)
    for rate in ("iv-2/r_warm_round", "iv-2/r_warm_edge"):
        got = {t.card for t in effects[EffectId(rate)].each if isinstance(t, CardTarget)}
        assert got == {i for i, c in crossing.items() if c.get("street") != "stamp"}


def test_a_case_and_the_card_that_unpicks_it_are_reached_together(effects: dict[EffectId, Effect]) -> None:
    assert unpaired(effects, CASES) == []
    for rate in ("iv-3/r_unpick_share", "iv-4/r_keeper_unmake_lens", "iv-5/r_keeper_unmake_row"):
        assert len(effects[EffectId(rate)].reaches) > 1


@pytest.mark.parametrize(("table", "row", "test"), [
    ("targets-2.jsonl", '"iv-2/r_warm_round", "kind": "street"', test_what_acts_on_a_crossing_reaches_every_crossing_card),
    ("targets-9.jsonl", "", test_what_acts_on_a_crossing_reaches_every_crossing_card)])
def test_a_wrong_crossing_list_fails(files: dict[str, str], table: str, row: str,
                                     test: Callable[[dict[str, str], dict[EffectId, Effect]], None]) -> None:
    skip = json.dumps({"field": "skips", "phrase": "iv-3/r_route_long", "kind": "street", "ids": ["stamp"]})
    faulty = {**files, table: files[table].replace(row, row.replace("iv-", "gone-")) if row else skip}
    assert faulty[table] != files.get(table)
    made = compile_effects(faulty, parse)
    assert made.problems == []
    with pytest.raises(AssertionError):
        test(faulty, made.effects)


def test_a_multiplier_that_forgets_an_exception_fails(files: dict[str, str]) -> None:
    faulty = {**files, "targets-2.jsonl": files["targets-2.jsonl"].replace('"iv-4/r_line_lamps_still", ', "")}
    assert faulty != files
    made = compile_effects(faulty, parse)
    assert made.problems == []
    with pytest.raises(AssertionError):
        test_the_still_multiplies_every_lamp_night_but_four(made.effects)


@pytest.mark.parametrize(("row", "says"), [
    ({"rates": ["v-1/r_gone"], "change": "guard_wood"}, "r_gone"),
    ({"rates": ["v-5/r_clay_footing"], "change": "gone"}, "no state"),
    ({"rates": ["v-5/r_clay_footing"], "walkers_less": 1}, "counts no walkers"),
    ({"rates": ["iv-1/r_find_paper"], "walkers_at_most": {"card": "ii-1/walk_1", "of": 1, "less": "street_loads"}},
     "doesn't count"),
    ({"rates": ["iii-8/r_price_sticks_each"], "floor_of": ["iii-8/r_gone"], "floor_before": []}, "aren't there"),
    ({"rates": ["v-5/r_clay_footing"], "instead": {"when": "always", "person": "gone"}}, "no person"),
    ({"rates": [], "sooner": 1}, "unknown field")])
def test_a_planted_fault_in_an_extra_field_is_found(files: dict[str, str], row: dict[str, Any], says: str) -> None:
    faulty = compile_effects({**files, "effect-fields-9.jsonl": json.dumps(row)}, parse).problems
    assert len(faulty) == 1
    assert says in faulty[0]


def test_a_gift_of_an_unknown_amount_is_a_problem(files: dict[str, str]) -> None:
    beat = json.dumps({"id": "B_new", "takes": [{"when": "always", "what": "meat", "amount": "some"}]})
    faulty = compile_effects({**files, "v-1/beats-9.jsonl": beat}, parse).problems
    assert len(faulty) == 1
    assert faulty[0].startswith("v-1/B_new/takes/0: ")


def test_a_state_going_up_must_be_a_state(files: dict[str, str]) -> None:
    table = files["targets-1.jsonl"] + files["targets-2.jsonl"]
    assert "game:up:water_in" in table
    faulty = {p: t.replace("game:up:water_in", "game:up:gone") for p, t in files.items()}
    assert any("no state 'gone'" in p for p in compile_effects(faulty, parse).problems)


def test_the_still_multiplies_every_lamp_night_but_four(effects: dict[EffectId, Effect]) -> None:
    got = multiplied(effects, EffectId("iv-4/r_still_lamps"), "lamp_nights")
    assert not {"iv-4/r_line_lamps_still", "iv-5/r_old_oil_burn", "iv-5/r_oil_legs_night", "iv-5/r_oil_ralph_night"} & set(got)
    assert {"iv-5/r_oil_causeway", "iv-5/r_oil_watch", "iv-7/r_carry_oil"} <= set(got)


@pytest.mark.parametrize(("text", "want"), [("2/3", Fraction(2, 3)), (0.1, Fraction(1, 10)), (-3, Fraction(-3))])
def test_amounts_are_exact(text: object, want: Fraction) -> None:
    assert exact(text) == want


def rate(**change: object) -> str:
    acts = {"on": "store", "of": "meals", "op": "add", "per": "day"} | {k: v for k, v in change.items() if k != "takes_over"}
    return json.dumps({"id": "r_new", "when": "always", "what": "", "amount": 1, "acts": acts,
                       "takes_over": change.get("takes_over", [])})


@pytest.mark.parametrize(("line", "says"), [
    (rate(of="nothing_known"), "no target for of 'nothing_known'"), (rate(scope="nowhere"), "no target for scope 'nowhere'"),
    (rate(per="fortnight"), "fortnight"), (rate(op="swap"), "swap"), (rate(on="smell"), "smell"),
    (rate(takes_over=["r_gone"]), "isn't there"), (rate(takes_over=["r_lamps"]), "name its stretch"),
    (rate(takes_over=["r_new"]), "circle")])
def test_a_planted_fault_names_its_record(files: dict[str, str], line: str, says: str) -> None:
    faulty = compile_effects({**files, "v-1/rates-9.jsonl": line}, parse).problems
    assert len(faulty) == 1
    assert faulty[0].startswith("v-1/r_new: ") and says in faulty[0]


def test_a_planted_fault_in_the_table_is_found(files: dict[str, str]) -> None:
    table = files["targets-2.jsonl"]
    gone = table.replace('"field": "also"', '"field": "unused"')
    assert gone != table
    assert unpaired(compile_effects({**files, "targets-2.jsonl": gone}, parse).effects, CASES)
    lost = table.replace('"iv-4/r_line_lamps_still"', '"iv-4/r_line_lamps_gone"')
    assert lost != table
    assert any("r_line_lamps_gone" in p for p in compile_effects({**files, "targets-2.jsonl": lost}, parse).problems)


def test_a_change_of_answer_compiles_its_costs_and_gifts(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    offers: list[dict[str, Any]] = [json.loads(line) for p, t in files.items() if p.endswith("offers.jsonl")
                                    for line in t.splitlines()]
    changes: list[dict[str, Any]] = []
    for offer in offers:
        change: dict[str, Any] = offer.get("change") or {}
        changes += entries(change, "answers")
    costs: list[Any] = [a.get("cost") or {} for a in changes]
    cases: list[dict[str, Any]] = []
    for cost in costs:
        cases += cost if isinstance(cost, list) else [{"cost": cost}]
    want = sum(len(case["cost"]) for case in cases)
    want += sum(len(entries(a, key)) for a in changes for key in ("gives", "takes"))
    assert want > 50
    assert sum("/change/" in i for i in effects) == want


def test_a_cost_that_depends_keeps_its_condition(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    raw = [json.loads(line) for p, t in files.items() if p.endswith("offers.jsonl") for line in t.splitlines()]
    want = [(f"{o['id']}/{a['id']}", case["when"]) for o in raw for a in o["answers"] if isinstance(a["cost"], list)
            for case in a["cost"] for _ in case["cost"]]
    assert len(want) > 10
    got = [(i.rsplit("/cost/", 1)[0], e.when.name) for i, e in effects.items() if "/cost/" in i and isinstance(e.when, Atom)]
    assert set(want) <= set(got) | {(i, "always") for i, _ in want}
