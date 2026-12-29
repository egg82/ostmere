"""EN77: what a save holds by a name out of the sheets, and content/reset/released.jsonl, which keeps those a release had,
with what of each may not change (content/reset/sheets/format.md, "Changing a released stretch"). The game's own words (an enum's, a saved value's tag, a `game:` consumer) are code, and are not listed."""
import hashlib
import json
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from typing import Any

from ...engine.core.ids import CardId, OfferId
from ..catalogue import Catalogue
from ..conditions import Join, Not
from ..ids import BUILT, StateId, StretchId, SumId
from ..parse import parse
from ..records import Line, Slot, Stretch
from .named import named
from .source import Json


type Row = Mapping[str, Any]


LATE = frozenset({Slot.CHATTER, Slot.JOURNAL, Slot.NAG, Slot.SCREEN})
"""The slots whose lines wait for whoever hasn't heard them. A goal, a return and a raid speak of now."""
NEW = {"beats": "beat", "offers": "question", "play": "card", "lines": "line"}


BY_NAMING = frozenset(("store", "person", "crew", "bill", "place"))
"""An id of no stretch of one of these kinds is released only once something of a released stretch names it. Every skill
is: the hand-over writes into a town's save each skill it had before."""


def place(line: Line) -> str:
    """What a new version of a line shares with the one that is there."""
    where = line.where.value if isinstance(line.where, Slot) else line.where
    return f"{line.stretch} {where} {line.seq}"


def _marks(made: Catalogue) -> Mapping[str, Row]:
    """What the file holds of an entry beside its name: a card's stages, a line's place, and for an entry known by its place
    in a list, `is`, which says what it does, and `when`. Never an amount."""
    out = dict[str, Row]()
    for card in made.cards.values():
        out[f"card/{card.id}"] = {"stages": card.stages}
    for group in made.lines.values():
        for line in group:
            out[f"line/{line.id}"] = {"at": place(line)}
    stages = {effect.id: stage for card in made.cards.values() for effect, stage in card.pays}
    for name, e in made.effects.items():
        if name.rpartition("/")[2].isdigit():
            unit = f" {e.unit}" if e.unit else ""
            stage = "" if stages.get(name) is None else f" at stage {stages[name]}"
            out[f"effect/{name}"] = {"is": f"{e.on.value} {e.of} {e.op.value} {e.per.value}{unit}{stage}",
                                     "when": hashlib.sha256(repr(e.when).encode()).hexdigest()[:12]}
    return out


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


def _reached(made: Catalogue, upto: frozenset[StretchId]) -> frozenset[str]:
    """What the records of the stretches `upto` name, as `<kind>/<name>`. With them go those of no stretch that a town has
    from its first day: the states the game gives (EN14) and the needs."""
    of = ids(made)
    records: list[object] = [made.needs, made.opens, made.town_needs]
    records += [s for s in made.states.values() if s.stretch in upto or not s.stretch]
    records += [s for s in made.stretches if s.id in upto]
    for group in (made.beats.values(), made.questions.values(), made.cards.values(), made.crews, made.screens, made.carried,
                  *made.lines.values()):
        records += [r for r in group if r.stretch in upto]
    records += [e for name, e in made.effects.items() if of[f"effect/{name}"] in upto]
    walked = set[tuple[int, object]]()
    found = {one for record in records for one in named(record, walked=walked)}
    found |= {one for kind, name in found if kind == "sum" and name != BUILT for one in named(made.sums[SumId(name)])}
    found |= {(kind, value) for who, state in found if who == "who"
              for value in made.states[StateId(state)].values for kind in ("person", "crew")}
    return frozenset(f"{kind}/{name}" for kind, name in found)


def read_released(text: str) -> dict[str, Row]:
    """content/reset/released.jsonl, by id: `{"id": "<kind>/<name>"}` for each id a release had. None is ever taken out: what
    is not wanted any more has `"when": "!always"`."""
    return {r["id"]: r for r in (json.loads(line) for line in text.splitlines() if line.strip())}


def added(text: str, made: Catalogue, last: StretchId) -> str:
    """`text` with each id of `made` it lacks, of a stretch up to `last`, or of none and in `_reached`. A later stretch is still
    closed and may change. Nothing is dropped, and the rows are in the order of their ids."""
    order = {s.id: s.order for s in made.stretches}
    rows = read_released(text)
    marks = _marks(made)
    upto = frozenset(i for i, at in order.items() if at <= order[last])
    reached = _reached(made, upto)
    for name, stretch in ids(made).items():
        if stretch in upto if stretch else name.partition("/")[0] not in BY_NAMING or name in reached:
            rows.setdefault(name, {"id": name, **marks.get(name, {})})
    return "".join(json.dumps(rows[name], ensure_ascii=False) + "\n" for name in sorted(rows))


def kept(made: Catalogue, released: Mapping[str, Row]) -> Iterator[str]:
    """EN77. `when` is looked at only where another entry of the list does the same, since nothing else tells them apart."""
    there, marks = ids(made), _marks(made)
    alike = Counter((name.rpartition("/")[0], mark["is"]) for name, mark in marks.items() if "is" in mark)
    for name, row in released.items():
        if name not in there:
            yield f"{name}: a release had it, and it isn't here"
            continue
        mark = marks.get(name, {})
        if "stages" in row and row["stages"] != mark["stages"]:
            yield f"{name}: released with {row['stages']} stages, and has {mark['stages']}: a released card keeps its number"
        elif "is" in row and (row["is"] != mark["is"]
                              or alike[name.rpartition("/")[0], mark["is"]] > 1 and row["when"] != mark["when"]):
            yield f"{name}: not the entry a release had there ({row['is']}): an entry keeps its place, and new ones go at the end"


def may_join(rows: Mapping[str, Sequence[tuple[str, Json]]], stretches: Sequence[Stretch]) -> frozenset[str]:
    """Each beat, question, card and line, as `<kind>/<id>`, that may be added to its stretch once that is released: it says
    `late`, or its `when` ends in `& !(...)` with the stretch's own `ends`."""
    over = {s.id: Not(s.ends) for s in stretches}

    def may(at: str, r: Json) -> bool:
        when, guard = parse(r.get("when", "always")), over[StretchId(at)]
        return r.get("late") is True or when == guard or isinstance(when, Join) and when.every and when.parts[-1:] == (guard,)

    return frozenset(f"{name}/{r['id']}" for kind, name in NEW.items() for at, r in rows.get(kind, ()) if may(at, r))


def newcomers(made: Catalogue, released: Mapping[str, Row], joins: frozenset[str]) -> Iterator[str]:
    """What a released stretch didn't have, would reach somebody long past it, and isn't in `joins`."""
    open_ = {s.id for s in made.stretches if f"stretch/{s.id}" in released}
    heard = {row["at"] for row in released.values() if "at" in row}
    found = [(f"beat/{b.id}", b.stretch) for b in made.beats.values()]
    found += [(f"question/{q.id}", q.stretch) for q in made.questions.values()]
    found += [(f"card/{c.id}", c.stretch) for c in made.cards.values()]
    found += [(f"line/{line.id}", line.stretch) for group in made.lines.values() for line in group
              if line.where in LATE and place(line) not in heard]
    for name, stretch in found:
        if stretch in open_ and name not in released and name not in joins:
            yield (f"{name}: new to {stretch}, which is released: give it `\"late\": true` if it is for everybody whenever they "
                   f"get to it, or else end its `when` in `& !(...)` with {stretch}'s `ends` in the brackets")
