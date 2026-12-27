"""The compile step over the real sheets, against the sheet tools' own reader, and red on planted faults."""
import json
from fractions import Fraction
from functools import cache
from typing import Any

import pytest
from tests.design.design_sheets import files, loaded
from tests.design.sheet_said import Rows, rows

from ashfall_app.design.cards import Again
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.carried import renamed
from ashfall_app.design.compile.census import census
from ashfall_app.design.compile.given import GIVEN
from ashfall_app.design.compile.source import Source, read
from ashfall_app.design.conditions import Atom, Condition, Fact, Join
from ashfall_app.design.effect_sheets import by_kind, compile_effects, known
from ashfall_app.design.effects import CardTarget, SceneTarget
from ashfall_app.design.evaluate import reads
from ashfall_app.design.ids import EffectId, StretchId
from ashfall_app.design.parse import parse
from ashfall_app.design.records import Slot
from ashfall_app.design.targets import Targets
from ashfall_app.engine.core.ids import CardId


@cache
def raw() -> Rows:
    return renamed(rows(files()))


def test_counts_and_texts_are_the_sheets(made: Catalogue) -> None:
    sheets = [*loaded()]
    raw = {kind: [r["id"] for s in sheets for r in s[kind]] for kind in ("states", "beats", "offers", "play")}
    twins = {r["id"]: r["to"] for s in sheets for r in s["carried"] if r["keeps"] == "share"}
    raw["play"] = [twins[i] if i in raw["play"][:n] else i for n, i in enumerate(raw["play"])]
    got = {"states": made.states, "beats": made.beats, "offers": made.questions, "play": made.cards}
    counts = {kind: len(ids) for kind, ids in got.items()} | {"lines": len(made.line_ids), "sums": len(made.sums)}
    print(counts)
    raw["states"] += GIVEN
    for kind, ids in raw.items():
        assert ids and list(got[kind]) == ids, kind
    texts = {r["id"]: (r["text"], float(r["seq"]), r["in"]) for _, r in renamed(rows(files()))["lines"]}
    assert {line.id: (line.text, float(line.seq), line.where.value if isinstance(line.where, Slot) else line.where)
            for group in made.lines.values() for line in group} == texts


def test_a_new_field_is_on_neither_list() -> None:
    rows = read(files())
    assert not list(census(rows))
    for kind in rows:
        at, first = rows[kind][0]
        assert list(census({kind: [(at, first | {"unheard_of": 1})]})), kind


def test_the_order_the_files_come_in_makes_no_difference(made: Catalogue) -> None:
    """A disk lists them in any order. Without the lines, most of the compile."""
    unspoken = {p: "" if "/lines" in p else files()[p] for p in sorted(files(), reverse=True)}
    assert list(unspoken) != list(files())
    here = list(compile_found(unspoken)[0].effects)
    assert here and here == list(made.effects)


def test_a_second_record_with_an_id_is_a_fault() -> None:
    path = "i-1/states.jsonl"
    # Without the lines, most of the compile: a state read twice needs none.
    unspoken = {p: "" if "/lines" in p else text for p, text in files().items()}
    first = unspoken[path].splitlines()[0]
    name = json.loads(first)["id"]
    assert any(p.startswith(f"i-1/{name}: a second states") for p in compile_found(unspoken | {path: unspoken[path] + "\n" + first})[1])


def test_an_outcome_says_that_it_is_the_worst_and_that_it_harms() -> None:
    """Rulings 442 and 457: two fields, each off unless the sheet says so."""
    path = "i-2/play.jsonl"
    # Without the lines, most of the compile.
    unspoken = {p: "" if "/lines" in p else text for p, text in files().items()}
    records = [json.loads(line) for line in unspoken[path].splitlines()]
    card = next(r for r in records if r["id"] == "hunt_wolf")
    card["outcomes"] = [{k: v for k, v in o.items() if k not in ("worst", "harms")} for o in card["outcomes"]]
    card["outcomes"][1]["worst"], card["outcomes"][-1]["harms"] = True, True
    made = compile_found(unspoken | {path: "\n".join(map(json.dumps, records))})[0]
    said = [(o.worst, o.harms) for o in made.cards[CardId("hunt_wolf")].outcomes]
    assert len(said) > 2 and said == [(n == 1, n == len(said) - 1) for n in range(len(said))]


@pytest.mark.parametrize("kind", ["card", "person", "word"])
def test_a_rate_is_shown_as_one_thing_only(kind: str) -> None:
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    first, _, rest = found["i-1/rates.jsonl"].partition("\n")
    record = json.loads(first)
    shown = {kind: "a", "word" if kind != "word" else "card": "b"}
    faulty = found | {"i-1/rates.jsonl": json.dumps(record | {"shown_as": shown}) + "\n" + rest}
    assert any("can't be shown as" in p for p in compile_found(faulty)[1])


def test_what_leaves_with_a_party_and_what_happens_at_once_are_read(made: Catalogue) -> None:
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    planted: list[str] = []
    for path, field in (("ii-7/rates.jsonl", "as_they_leave"), ("ii-7/play.jsonl", "at_once")):
        first, _, rest = found[path].partition("\n")
        record = json.loads(first)
        found[path] = json.dumps(record | {field: True}) + "\n" + rest
        planted.append(record["id"])
    rate, card = EffectId(f"ii-7/{planted[0]}"), CardId(planted[1])
    now, _ = compile_found(found)
    assert (now.effects[rate].as_they_leave, now.cards[card].at_once) == (True, True)
    assert (made.effects[rate].as_they_leave, made.cards[card].at_once) == (False, False)


def test_a_place_or_a_companion_that_isnt_there_is_a_fault() -> None:
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    planted = (("ii-7/scene.jsonl", "the_dog", {"with": {"person": "player", "card": "anchor"}}),
               ("iii-6/scene.jsonl", "kates_lens", {"with": {"person": "nobody"}}),
               ("iii-8/scene.jsonl", "second_anchor", {"with": {"piece": "no_such_piece"}}),
               ("iii-4/play.jsonl", "anchor", {"spot": "work"}),
               ("spots.jsonl", "hall_kate", {"instead": [{"when": "always", "spot": "nowhere"}]}))
    for path, name, wrong in planted:
        records = [json.loads(line) for line in found[path].splitlines()]
        assert [r["id"] for r in records].count(name) == 1, name
        found[path] = "\n".join(json.dumps(r | wrong if r["id"] == name else r) for r in records)
    told = compile_found(found)[1]
    for path, name, _ in planted:
        assert any(p.startswith(f"{path.rpartition('/')[0]}/{name}: ") for p in told), (name, told[:9])


CLOCK: dict[str, Any] = {"id": "a_clock", "who": None, "when": "always", "stages": 3, "inputs": {}, "work_hh": "1/80", "skill": None, "pays": [],
         "source": "test", "place": "town", "passes": True}
UNFIT: dict[str, dict[str, Any]] = {
    "who": {"who": "player"}, "crew": {"crew": {"kind": "anyone"}}, "hours_out": {"hours_out": 2},
    "at_share": {"at_share": True}, "kind": {"kind": "standing"}, "lands": {"lands": "light"}, "at_once": {"at_once": True},
    "own_days": {"inputs": {"own_days": 1}}, "no_time": {"work_hh": 0}}


def test_a_card_that_passes_names_nobody_and_a_time() -> None:
    """In one compile: the card as it should be, one tapped again, and one for each thing that it can't have beside it."""
    cards = [CLOCK, CLOCK | {"id": "tapped", "stages": None, "again": "tap"}, CLOCK | {"id": "tapped_thrice", "stages": 3, "again": "tap"}, *(CLOCK | more | {"id": f"bad_{n}"} for n, more in UNFIT.items())]
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    found["i-1/play.jsonl"] += "\n" + "\n".join(map(json.dumps, cards))
    made, told = compile_found(found)
    faults = {p.split(":")[0] for p in told if p.startswith(("i-1/bad_", "i-1/a_clock", "i-1/tapped"))}
    assert faults == {f"i-1/bad_{n}" for n in UNFIT}, told[:9]
    clock, tapped = made.cards[CardId("a_clock")], made.cards[CardId("tapped")]
    assert (clock.passes, clock.stages, clock.work_hh[0].value, clock.again) == (True, 3, Fraction(1, 80), None)
    assert (tapped.passes, tapped.again) == (True, Again.TAP)
    thrice = made.cards[CardId("tapped_thrice")]
    assert (thrice.stages, thrice.again) == (3, Again.TAP)
    own = {r["id"] for _, r in raw()["play"] if r.get("passes")}
    assert own and {name for name, card in made.cards.items() if card.passes} == own | {"a_clock", "tapped", "tapped_thrice"}


def test_a_person_is_only_for_what_comes_with_a_trip() -> None:
    text = files()["ii-7/rates.jsonl"]
    strips = next(r for r in map(json.loads, text.splitlines()) if r["id"] == "r_strip_meat")
    for acts in ({"for": None, "per": "day"}, {"person": "nobody"}):
        wrong = strips | {"acts": {k: v for k, v in (strips["acts"] | acts).items() if v is not None}}
        problems = compile_effects(files() | {"ii-7/rates.jsonl": json.dumps(wrong)}, parse).problems
        assert any(p.startswith("ii-7/r_strip_meat: ") for p in problems), acts


def test_every_card_and_scene_an_effect_names_is_a_record(made: Catalogue) -> None:
    cards, scenes = set[str](), set[str]()
    for e in made.effects.values():
        targets = (*e.reaches, *e.within, *e.each, *(e.instead.reaches if e.instead else ()))
        cards |= {t.card for t in targets if isinstance(t, CardTarget)}
        cards |= {e.walkers.most.card} if e.walkers and e.walkers.most else set()
        scenes |= {t.beat for t in targets if isinstance(t, SceneTarget)}
    assert cards and cards <= made.cards.keys()
    assert scenes and scenes <= made.beats.keys()


def _opened(when: Condition) -> list[str]:
    """The stretches a tree needs open: its own atom, or one joined with `&` at the top."""
    parts = when.parts if isinstance(when, Join) and when.every else (when,)
    return [p.name for p in parts if isinstance(p, Atom) and p.fact is Fact.OPENED]


def test_a_record_reads_that_its_stretch_has_opened_and_never_how(made: Catalogue) -> None:
    gated = {f"{kind}/{r.id}": (r.stretch, r.when) for kind, rs in (("beat", made.beats), ("question", made.questions), ("card", made.cards))
             for r in rs.values()}
    gated |= {f"line/{r.id}": (r.stretch, r.when) for rs in made.lines.values() for r in rs if isinstance(r.where, Slot)}
    gated |= {f"rate/{e.id}": (StretchId(e.id.split("/")[0]), e.when) for e in made.effects.values() if e.id.count("/") == 1}
    assert {name.split("/")[0] for name in gated} == {"beat", "question", "card", "line", "rate"}
    assert not [name for name, (stretch, when) in gated.items() if _opened(when) != [stretch]]
    ids = {s.id for s in made.stretches}
    assert all(set(_opened(crew.when)) <= ids and _opened(crew.when) for crew in made.crews)
    assert all(_opened(case.when) for cases in made.people.values() for case in cases)
    assert not any(name[0] is Fact.OPENED for s in made.stretches for tree in (s.opens, s.ends) for name in reads(tree))


def test_a_gift_can_be_multiplied_by_a_count_and_by_nothing_else() -> None:
    rows = read(files())
    src = Source(rows, Targets((r for _, r in rows["targets"]), known(by_kind(files()))))
    count, flag = (next(r["id"] for _, r in rows["states"] if r["kind"] == kind) for kind in ("count", "flag"))
    gift = {"when": "always", "what": "meals", "amount": 10}
    assert [(m.each, m.amount) for m in src.moves({"gives": [gift, gift | {"each": count}], "takes": [gift | {"each": count}]})] == [
        (None, 10), (count, 10), (count, 10)]
    for wrong in ({"each": flag}, {"each": "unheard_of"}, {"each": count, "amount": "all"}):
        with pytest.raises(ValueError, match="each: "):
            src.moves({"gives": [gift | wrong]})
    beat = next(r for _, r in rows["beats"])
    assert not list(census({"beats": [("", beat | {"gives": [gift | {"each": count}], "takes": [gift | {"each": count}]})]}))


def test_a_scene_can_land_at_its_instant_but_not_repeat_or_chain() -> None:
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    path = "i-1/beats.jsonl"
    *first, rest = found[path].split("\n", 3)
    records = [{k: v for k, v in json.loads(row).items() if k not in ("at_once", "repeats")} | {"lands": "now"} for row in first]
    fields: tuple[dict[str, bool], ...] = ({}, {"at_once": True}, {"repeats": True})
    made, problems = compile_found(found | {path: "\n".join([*(json.dumps(r | f) for r, f in zip(records, fields, strict=True)), rest])})
    ids = [str(r["id"]) for r in records]
    own = {r["id"] for _, r in raw()["beats"] if r["lands"] == "now"} - {*ids}
    assert [b.id for b in made.lands_now if b.id not in own] == ids and own < {b.id for b in made.lands_now}
    assert [any(name in p and "lands now" in p for p in problems) for name in ids] == [False, True, True]


TIMED: dict[str, Any] = {"when": "camp_level_1", "work_hh": "1/360"}
NEVER: dict[str, Any] = {"when": "always", "work_hh": 0}


@pytest.mark.parametrize(("cases", "refused"), [([TIMED, NEVER], True), ([TIMED], True), ([TIMED, NEVER | {"work_hh": "1/80"}], False)])
def test_a_card_with_no_end_takes_time_in_every_case(cases: list[dict[str, Any]], refused: bool) -> None:
    """Else it would go round at one instant in that case."""
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    path = "i-0/play.jsonl"
    records = [json.loads(row) for row in found[path].splitlines()]
    planted = "\n".join(json.dumps(r | {"work_hh": cases} if r["id"] == "rest" else r) for r in records)
    problems = compile_found(found | {path: planted})[1]
    assert any(p.startswith("i-0/rest: ValueError it has no end") for p in problems) is refused
