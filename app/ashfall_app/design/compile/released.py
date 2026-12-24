"""EN77: what a save holds by a name out of the sheets, and content/reset/released.jsonl, which keeps those a release had.
The game's own words (an enum's, a saved value's tag, a `game:` consumer) are code, and are not listed."""
import json
from collections.abc import Iterator, Mapping

from ...engine.core.ids import CardId, OfferId
from ..catalogue import Catalogue
from ..ids import StretchId


def ids(made: Catalogue) -> Mapping[str, StretchId]:
    """Each as `<kind>/<name>`, with the stretch it is of: "" for one that is of no one stretch."""
    stretches = {s.id for s in made.stretches}
    out = dict[str, StretchId]()

    def add(kind: str, name: str, stretch: StretchId = StretchId("")) -> None:
        out[f"{kind}/{name}"] = stretch

    for s in made.states.values():
        add("state", s.id, s.stretch)
        for value in s.values:
            add("value", f"{s.id}={value}", s.stretch)
    for s in made.stretches:
        add("stretch", s.id, s.id)
    for beat in made.beats.values():
        add("beat", beat.id, beat.stretch)
    for q in made.questions.values():
        add("question", q.id, q.stretch)
        for answer in q.answers:
            add("answer", f"{q.id}/{answer.id}", q.stretch)
    for card in made.cards.values():
        add("card", card.id, card.stretch)
        for outcome in card.outcomes:
            add("outcome", f"{card.id}/{outcome.id}", card.stretch)
    for group in made.lines.values():
        for line in group:
            add("line", line.id, line.stretch)
            add("seq", f"{line.id}={line.seq}", line.stretch)
    for effect in made.effects:
        head = effect.split("/")[0]
        add("effect", effect, StretchId(head) if head in stretches else
            made.questions[OfferId(head)].stretch if head in made.questions else made.cards[CardId(head)].stretch)
    for kind, found in (("store", made.stores), ("person", made.people), ("crew", [c.crew for c in made.crews]),
                        ("bill", [b.id for b in made.bill]),
                        ("skill", [s.id.removeprefix("skill:") for s in made.screens if s.fields.get("kind") == "skill"]),
                        ("place", [s.id for s in made.screens if s.kind == "pages"])):
        for name in found:
            add(kind, name)
    return out


def read_released(text: str) -> dict[str, bool]:
    """content/reset/released.jsonl: `{"id": "<kind>/<name>"}` for each id a release had, with `"gone": true` once it is taken
    out, which reserves it. The value is whether it should still be there."""
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return {r["id"]: not r.get("gone", False) for r in rows}


def added(text: str, made: Catalogue, last: StretchId) -> str:
    """`text` with each id of `made` it lacks, of a stretch up to `last` or of none. A later stretch is still closed and may
    change. Nothing is dropped, and the rows are in the order of their ids."""
    order = {s.id: s.order for s in made.stretches}
    rows = {r["id"]: r for r in (json.loads(line) for line in text.splitlines() if line.strip())}
    for name, stretch in ids(made).items():
        if not stretch or order[stretch] <= order[last]:
            rows.setdefault(name, {"id": name})
    return "".join(json.dumps(rows[name], ensure_ascii=False) + "\n" for name in sorted(rows))


def kept(made: Catalogue, released: Mapping[str, bool]) -> Iterator[str]:
    """EN77."""
    there = ids(made)
    for name, stays in released.items():
        if stays and name not in there:
            yield f"{name}: a release had it, and it is neither here nor reserved"
        elif not stays and name in there:
            yield f"{name}: reserved, and used again"
