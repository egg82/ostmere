"""Every rate, pay, cost and gift of the sheets reaches a known target (EN3, EN4, EN5, EN93, EN95, EN127, EN128)."""
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest

from ashfall_app.design.conditions import Atom, Condition, Fact
from ashfall_app.design.effect_sheets import acts_on_cards, compile_effects, multiplied, unpaired
from ashfall_app.design.effects import CardTarget, Effect, On
from ashfall_app.design.ids import EffectId
from ashfall_app.design.targets import exact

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
    raw: Counter[str] = Counter()
    for path, text in files.items():
        name = path.split("/")[-1]
        for line in text.splitlines():
            if name.startswith("rates"):
                raw[json.loads(line)["acts"]["on"]] += 1
            elif name.startswith("play"):
                raw.update(p["acts"]["on"] for p in json.loads(line)["pays"])
    assert raw.pop("said") > 300
    assert sum(raw.values()) > 1900
    ours = Counter(e.on.value for i, e in effects.items() if "/cost/" not in i and "/gives/" not in i and "/takes/" not in i)
    assert ours == raw


def test_only_a_shown_number_reaches_nothing(effects: dict[EffectId, Effect]) -> None:
    assert [i for i, e in effects.items() if not e.reaches and e.on is not On.SHOWN] == []


def test_what_acts_on_a_crossing_reaches_every_crossing_card(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    cards = [(p.split("/")[0], json.loads(line)) for p, t in files.items() if p.split("/")[-1].startswith("play")
             for line in t.splitlines()]
    crossing = {f"{s}/{c['id']}": c for s, c in cards if c.get("crosses")}
    assert len(crossing) > 50
    each = {t.card for t in effects[EffectId("iv-1/r_wasps_door")].each if isinstance(t, CardTarget)}
    assert each == set(crossing)
    for rate in ("iv-2/r_warm_round", "iv-2/r_warm_edge"):
        got = {t.card for t in effects[EffectId(rate)].each if isinstance(t, CardTarget)}
        assert got == {i for i, c in crossing.items() if c.get("street") != "stamp"}
    assert set(acts_on_cards(effects[EffectId("iv-1/r_walk_mark")])) == {i for i, c in crossing.items() if c.get("outcomes")}


def test_a_case_and_the_card_that_unpicks_it_are_reached_together(effects: dict[EffectId, Effect]) -> None:
    assert unpaired(effects, CASES) == []
    for rate in ("iv-3/r_unpick_off", "iv-3/r_clerk_lost", "iv-4/r_keeper_unmake_lens"):
        assert len(effects[EffectId(rate)].reaches) > 1


def test_the_still_multiplies_every_lamp_night_but_four(effects: dict[EffectId, Effect]) -> None:
    got = multiplied(effects, EffectId("iv-4/r_still_lamps"), "lamp_nights")
    assert not {"iv-4/r_line_lamps_still", "iv-5/r_old_oil_burn", "iv-5/r_oil_legs_night", "iv-5/r_oil_ralph_night"} & set(got)
    assert {"iv-5/r_oil_causeway", "iv-5/r_oil_watch", "iv-7/r_names_can"} <= set(got)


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


def test_a_cost_that_depends_keeps_its_condition(files: dict[str, str], effects: dict[EffectId, Effect]) -> None:
    raw = [json.loads(line) for p, t in files.items() if p.endswith("offers.jsonl") for line in t.splitlines()]
    want = [(f"{o['id']}/{a['id']}", case["when"]) for o in raw for a in o["answers"] if isinstance(a["cost"], list)
            for case in a["cost"] for _ in case["cost"]]
    assert len(want) > 10
    got = [(i.rsplit("/cost/", 1)[0], e.when.name) for i, e in effects.items() if "/cost/" in i and isinstance(e.when, Atom)]
    assert set(want) <= set(got) | {(i, "always") for i, _ in want}
