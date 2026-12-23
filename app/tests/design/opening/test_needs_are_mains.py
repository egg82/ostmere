"""The needs' records against main's own: each amount, and what it hangs on."""
from fractions import Fraction

from tests.design.opening.opening_sheets import Row, rows
from tests.design.opening.test_opening_is_mains import NEEDS, main, old


def field(kind: str, name: str, of: str) -> list[Row]:
    (value,) = (r["finished"][of] if of == "modifiers" else r[of] for r in old(kind) if r["id"] == name)
    return value["stores"] if of == "outcome" else value


def of_ten_thousand(amount: str | int) -> Fraction:
    return Fraction(amount) * 10_000


def test_the_drains_and_what_changes_them() -> None:
    needs = {r["need"] for r in rows("needs")}
    acts = [r for r in rows("rates") if r["acts"]["of"] in needs]
    drains = {(r["acts"]["of"], r["amount"]) for r in acts if r["acts"]["on"] == "need" and r["acts"]["op"] == "add"}
    assert drains == {(c["store"], c["items_per_hour"]) for a in old("standing") for c in a.get("costs", ()) if c["store"] in needs}
    said = {(r["when"].removeprefix("done:"), r["acts"]["of"], of_ten_thousand(r["amount"])) for r in acts if r["acts"]["op"] == "times"}
    changes = [(i, m) for kind, i, f in NEEDS if f in ("effects", "modifiers") for m in field(kind, i, f) if m.get("flow") == "cost"]
    assert said == {(i, m["store"], m["amount_bp"]) for i, m in changes}
    gifts = {(r["acts"]["for"], r["acts"]["of"], r["amount"]) for r in acts if r["acts"]["per"] == "each"}
    assert gifts == {(i, s["store"], s["items"]) for _, i, f in NEEDS if f == "outcome" for s in field("cards", i, f)}
    starts = {(r["acts"]["of"], r["amount"]) for r in acts if r["acts"]["per"] == "once"}
    assert starts == {(s["id"], s["initial_items"]) for s in old("stores") if s["id"] in needs and "initial_items" in s}


def test_the_fills_and_the_slower_hands() -> None:
    warmth, _, energy = rows("needs")
    (fire,), (rest,) = field("standing", "fire", "makes"), field("cards", "rest", "makes")
    (stool,), (bed,) = field("cards", "make_stool", "modifiers"), field("cards", "raised_bed", "modifiers")
    assert (warmth["need"], warmth["fill"]["rate"], warmth["fill"]["amount"]) == (fire["store"], "need_fire", fire["items_per_hour"])
    assert (energy["need"], energy["fill"]["card"], energy["fill"]["amount"]) == (rest["store"], "rest", rest["items_per_hour"])
    assert [(t["when"], of_ten_thousand(t["by"])) for t in energy["fill"]["times"]] == [
        ("done:make_stool", stool["amount_bp"]), ("done:raised_bed", bed["amount_bp"])]
    for need in (warmth, energy):
        (hands,) = field("chips", need["slows"]["state"], "effects")
        assert hands["id"] == "hands" and of_ten_thousand(need["slows"]["hands"]) == hands["amount_bp"]
    opens = [u["id"] for u in next(c for c in old("cards") if c["id"] == "strike_fire")["finished"]["unlocks"] if u["unlock_kind"] == "chip"]
    assert opens == ["cold"] and warmth["slows"]["when"] == "done:strike_fire"


def test_a_need_has_no_word_as_a_store() -> None:
    items = {r["id"] for r in rows("ui-words") if r["kind"] == "item"}
    assert "wattle" in items and not items & {r["need"] for r in rows("needs")}


def test_each_need_is_told_in_mains_words_and_order() -> None:
    word = {(r["kind"], r["id"]): r["from"].partition("#")[2] for r in rows("ui-words")}
    rate = {r["id"]: of_ten_thousand(r["amount"]) for r in rows("rates")}
    first = {u["id"] for u in main()[0]["start"] if u["unlock_kind"] == "chip"}
    assert len(rows("needs")) == len(old("chips"))
    for need, chip in zip(rows("needs"), old("chips"), strict=True):
        told, (effect,) = need["told"], chip["effects"]
        assert (told["state"], told["tone"], told["opens"] == "always") == (chip["id"], chip["tone"], chip["id"] in first)
        assert (word["need", chip["id"]], word["need_cost", chip["id"]]) == (chip["label_key"], chip["cost_key"])
        assert (rate[told["rate"]] if told["rate"] else of_ten_thousand(need["slows"]["hands"])) == effect["amount_bp"]
