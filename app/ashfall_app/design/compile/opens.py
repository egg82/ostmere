"""What opens bit by bit in the opening: its opens.jsonl, and the parts of the page among its screen.jsonl."""
from ...engine.core.ids import SkillId, StoreId
from ..conditions import Condition
from ..ids import OPENING
from ..opening.opens import Opens, PagePart
from .source import Json, Source


def opens_of(src: Source) -> Opens:
    def one(at: str, r: Json) -> tuple[str, str, Condition]:
        if r["kind"] not in ("store", "skill"):
            raise ValueError(f"no kind {r['kind']!r}")
        if r["kind"] == "store" and r["id"] not in src.targets.known.ids["store"]:
            raise ValueError(f"no store {r['id']!r}")
        return r["kind"], r["id"], src.when(r["when"])

    made = [row for _, row in src.each("opens", one)]
    pages = {r["id"]: r["when"] for at, r in src.rows.get("screen", ()) if at == OPENING}
    if pages and (lost := [p.value for p in PagePart if p.value not in pages]):
        src.problems.append(f"{OPENING}/screen: nothing opens {lost}")
    return Opens({p: src.when(pages[p.value]) for p in PagePart if p.value in pages},
                 {StoreId(i): when for kind, i, when in made if kind == "store"}, {SkillId(i): when for kind, i, when in made if kind == "skill"})
