"""opens.jsonl and the parts of the page in screen.jsonl against what main's own unlocks open."""
from ashfall_app.design.opening.opens import PagePart
from tests.design.opening.opening_sheets import Row, rows
from tests.design.opening.test_opening_is_mains import main, old


def unlocked() -> dict[tuple[str, str], str]:
    """By kind and id, the first thing in main that opens it: a scene seen or a card done."""
    out: dict[tuple[str, str], str] = {(u["unlock_kind"], u["id"]): "always" for u in main()[0]["start"]}
    for kind, says, part in (("triggers", "seen", "outcome"), ("cards", "done", "finished")):
        for r in old(kind):
            for u in r.get(part, {}).get("unlocks", ()):
                out.setdefault((u["unlock_kind"], u["id"]), f"{says}:{r['id']}")
    asked, sheet = {f"seen:{t['id']}": t["when"] for t in old("triggers")}, {r["serves"].rpartition(" ")[2] for r in rows("beats")}
    return {k: when if when.partition(":")[2] in sheet else through(asked.get(when), out) or when for k, when in out.items()}


def through(asked: Row | None, out: dict[tuple[str, str], str]) -> str | None:
    """A trigger that no scene stands for opens with what it waits for."""
    if asked and asked["subject_kind"] == "unlocked":
        waits = out[asked["unlock_kind"], asked["id"]]
        return "done:evening" if waits == "seen:t_evening" else waits
    return "done:evening" if asked and (asked["subject_kind"], asked["id"]) == ("store", "evening") else None


def test_a_store_and_a_skill_open_as_mains_do() -> None:
    mains, sheet = unlocked(), {(r["kind"], r["id"]): r["when"] for r in rows("opens")}
    assert len(rows("opens")) == len(sheet) == 16
    assert sheet == {k: mains[k] for k in sheet}
    shut = {(kind, r["id"]) for kind in ("store", "skill") for r in old(f"{kind}s")} - set(sheet)
    assert {k[1] for k in shut if k in mains} <= {r["need"] for r in rows("needs")}, "main opens it and no record says so"


def test_a_part_of_the_page_opens_as_mains_feature_does() -> None:
    """The rules come with the evening's scene in main; the sheet writes the card that the scene lands with, at once."""
    dusk = next(r for r in rows("beats") if r["id"] == "t_evening")
    assert dusk["when"].startswith("done:evening &") and dusk["lands"] == "now"
    mains, page = unlocked(), {r["id"]: r["when"] for r in rows("screen")}
    assert {p: page[p.value] for p in PagePart} == {p: "done:evening" if (when := mains["feature", p.value]) == "seen:t_evening" else when for p in PagePart}
