"""States, scenes, questions and lines."""
from collections.abc import Mapping
from fractions import Fraction
from typing import Any

from ...engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ..conditions import ALWAYS, Atom, Case, Cases, Condition, Fact, Join, Not, Op, Value
from ..effects import CardTarget, Changed, Effect, PersonTarget, PlaceTarget, StoreTarget
from ..ids import KNOWN_OF, LONG_WORK, OPENING, BeatId, EffectId, PersonId, PlaceId, StateId, StretchId, SumId
from ..parts.levels import Level
from ..records import (HOME_SEQ, Answer, Beat, Blank, Clear, HomePart, Left, Line, LineMark, OnInstant, OnStage, OnVisit, Question, Slot, StateDef, StateKind,
                       Tap)
from ..sets import read_sets
from ..targets import exact, whole
from .leads import line_leads
from .page import WHERE
from .source import Json, Source, both

TALK = (Slot.CHATTER, Slot.NAG, Slot.JOURNAL, Slot.SCREEN)


def people(record: Json, key: str) -> tuple[PersonId, ...]:
    return tuple(PersonId(p) for p in record.get(key, ()))


def seats(record: Json) -> str | tuple[str, ...] | None:
    said = record.get("seats")
    return said if said is None or isinstance(said, str) else tuple(said)


def stands(record: Json) -> dict[str, tuple[str, str | None]]:
    return {name: (said["spot"], said.get("pose", said.get("side"))) for name, said in record.get("stands", {}).items()}


def state(src: Source, at: str, r: Json, levels: Mapping[str, Level]) -> StateDef:
    kind, night = StateKind(r["kind"]), r.get("nightly")
    start: Value = r.get("start", 0 if kind is StateKind.COUNT else None)
    rule: Cases[Value] | None = tuple(Case(src.when(c["when"]), c["value"]) for c in r["rule"]) if "rule" in r else None
    return StateDef(StateId(r["id"]), kind, tuple(r.get("values", ())), start, rule,
                    src.when(r["fixed"]) if "fixed" in r else None, bool(r.get("odd")) or night is not None,
                    (src.when(night["when"]), exact(night["stones"])) if night else None,
                    StretchId(at) if r.get("hushes") else None, r.get("on_board"),
                    src.cases(r["goes_out"], "rates", lambda listed: tuple(src.rate(at, i) for i in listed)) if "goes_out" in r else (),
                    StretchId(at), levels.get(r["id"]), PersonId(r["mark_of"]) if "mark_of" in r else None,
                    {value: whole(times) for value, times in r.get("ash", {}).items()},
                    waits=tuple(CardId(c) for c in r.get("waits", ())), waits_word=r.get("waits_word", ""))


def beat(src: Source, at: str, r: Json) -> Beat:
    lands, _, stage = r["lands"].partition("@")
    where = (OnStage(CardId(lands.removeprefix("card:")), int(stage)) if stage
             else {"visit": OnVisit(False), "light": OnVisit(True), "now": OnInstant()}[lands])
    if isinstance(where, OnInstant) and (r.get("at_once") or r.get("repeats")):
        src.problems.append(f"{at}/{r['id']}: a scene that lands now can't be at_once or repeat")
    if r.get("light_only") and lands != "light":
        src.problems.append(f"{at}/{r['id']}: light_only is for a scene that lands at light")
    return Beat(BeatId(r["id"]), StretchId(at), src.opened(at, src.when(r["when"])), where, r["light"],
                people(r, "who"), PlaceId(r["place"]), src.always_one(r["backdrop"], "picture", str), read_sets(r["sets"]), r.get("at_once", False),
                r.get("repeats", False), StateId(r["says"]) if "says" in r else None, people(r, "waits_for"), src.moves(r),
                tuple((src.when(c["when"]), CardId(c["card"])) for c in r.get("reopens", ())),
                tuple(Clear(src.when(c["when"]), BeatId(c["scene"]), tuple(StateId(s) for s in c["states"]))
                      for c in r.get("clears", ())), both(*src.hushed.get(at, ())),
                src.when(r["bill_from"]) if "bill_from" in r else None, seats(r), people(r, "heard"), stands(r), r.get("light_only", False),
                tuple((PersonId(m["person"]), src.when(m["when"])) for m in r.get("leaves_out", ())))


def changed(said: Json | None) -> Changed | None:
    """A change's `on`: exactly one store, card, place or person."""
    if said is None:
        return None
    if len(said) != 1:
        raise ValueError(f"`on` names exactly one thing, not {len(said)}")
    (kind, name), = said.items()
    match kind:
        case "store": return StoreTarget(StoreId(name))
        case "card": return CardTarget(CardId(name))
        case "place": return PlaceTarget(PlaceId(name))
        case "person": return PersonTarget(PersonId(name))
        case _: raise ValueError(f"`on` can't name a {kind}")


class Questions:
    def __init__(self, src: Source, effects: Mapping[EffectId, Effect]) -> None:
        self.src, self.effects = src, effects

    def cost(self, at: str, cost: Json | list[Json] | None) -> Cases[tuple[Effect, ...]]:
        """The effects made of it, numbered through its cases as compile_effects numbers them."""
        cases: list[Json] = cost if isinstance(cost, list) else [{"when": "always", "cost": cost or {}}]
        n, out = 0, list[Case[tuple[Effect, ...]]]()
        for case in cases:
            made = tuple(self.effects[EffectId(f"{at}/cost/{n + i}")] for i in range(len(case["cost"])))
            n += len(made)
            out.append(Case(self.src.when(case["when"]), made))
        return tuple(out)

    def answer(self, at: str, question: str, r: Json, prefix: str = "") -> Answer:
        grey = r.get("grey")
        greys = self.src.cases(grey, "line", LineKey) if grey else ()
        return Answer(AnswerId(r["id"]), tuple(LineKey(i) for i in r["card"]), self.src.when(r.get("when")), greys,
                      self.cost(f"{question}/{prefix}{r['id']}", r.get("cost")), self.src.moves(r), read_sets(r["sets"]),
                      r.get("counts") == "no" or r["id"] == "no",
                      self.src.rate(at, r["claimed_by"]) if "claimed_by" in r else None, tuple(CardId(c) for c in r.get("queues", ())))

    def question(self, at: str, r: Json) -> Question:
        src, name, left = self.src, r["id"], r["left"]
        bars = src.shut.get(name, ())
        change: Json = r.get("change") or {"until": "always", "answers": []}
        return Question(
            OfferId(name), StretchId(at), src.opened(at, src.when(r["when"]), *bars), people(r, "who"), PlaceId(r["place"]),
            LineKey(r["told"]) if "told" in r or at != OPENING else None, tuple(self.answer(at, name, a) for a in r["answers"]),
            Left(read_sets(left["sets"]), left.get("soon", False), self.cost(f"{name}/left", left.get("cost")), src.moves(left))
            if left else None,
            LineKey(r["holds"]) if "holds" in r else None, tuple(self.answer(at, name, a, "change/") for a in change["answers"]),
            both(src.when(change["until"]), *bars), both(src.when(r["again"]), *bars) if "again" in r else None,
            r.get("pick", False), changed(change.get("on")))


class Lines:
    def __init__(self, src: Source, sums: Mapping[tuple[str, str], tuple[Cases[SumId], str]], own: Mapping[str, SumId]) -> None:
        """`sums` by stretch and a fill's `from`; `own` by a fill that is its own sum."""
        self.src, self.sums, self.own = src, sums, own

    def line(self, at: str, r: Json) -> Line:
        slot = Slot(r["in"]) if r["in"] in Slot else None
        when, hush = self.src.when(r["when"]), ALWAYS
        leads = line_leads(r, when)
        if slot is not None:
            when = self.src.opened(at, when, *(self.src.quiet.get(at, ()) if slot in TALK else ()))
            if slot in TALK or slot is Slot.RETURN and r["seq"] != HOME_SEQ[HomePart.WAITING]:  # what is waiting is all of the coming home that plays under a hush (EN12)
                hush = both(*self.src.silence)
        elif r["in"].startswith((KNOWN_OF, LONG_WORK)):   # said from when its stretch opens, and it doesn't go when that is over
            when = both(Atom(Fact.OPENED, self.src.stretches[at].id), when)
        mark = LineMark(r["mark"]) if r.get("mark") is not None else None
        if mark and slot is not Slot.JOURNAL:
            raise ValueError("`mark` is a journal line's")
        return Line(LineKey(r["id"]), StretchId(at), slot or r["in"], exact(r["seq"]), r["who"], when, r["text"],
                    {k: self.blank(at, f) for k, f in r.get("fills", {}).items()}, read_sets(r.get("sets", {})),
                    r.get("silent", False), self.tap(r.get("tap")),
                    r.get("struck", False), hush, r.get("after_scene", False), leads, mark)

    def tap(self, tap: Any) -> Tap | None:
        return None if not tap else Tap() if tap is True else Tap(tap["name"], tap["spot"])

    def blank(self, at: str, fill: str | Json) -> Blank:
        if isinstance(fill, str):
            return Blank((Case(ALWAYS, self.own[fill]),), "")
        if "people" in fill:
            return Blank((), "", people=self.there(at, fill["people"]))
        cases, style = self.sums[at, fill["from"]]
        return Blank(cases, style, fill.get("zero", ""), fill.get("never", ""))

    def there(self, at: str, counted: Json) -> tuple[tuple[PersonId, Condition], ...]:
        """Those in the scene's `who`, in town or at the post, less its `but`. Somebody no state places is there."""
        who: list[str] = [p for _, r in self.src.rows["beats"] if r["id"] == counted["scene"] for p in r["who"]]
        states = {r["id"] for _, r in self.src.rows["states"]}
        but = {b if isinstance(b, str) else b["person"]: ALWAYS if isinstance(b, str) else self.src.when(b["when"]) for b in counted.get("but", ())}
        if not who or but.keys() - set(who):
            self.src.problems.append(f"{at}: a fill counts people of {counted['scene']!r}: {sorted(but.keys() - set(who)) or 'nobody'} isn't in it")

        def one(person: str) -> Condition:
            state = WHERE.get(person, f"{person}_is")
            here = Join(False, tuple(Atom(Fact.STATE, state, Op.IS, place) for place in ("town", "post"))) if state in states else ALWAYS
            return both(here, Not(but[person])) if person in but else here
        return tuple((PersonId(person), one(person)) for person in who if but.get(person) != ALWAYS)


def by_place(src: Source, lines: list[Line]) -> dict[Slot | str, tuple[Line, ...]]:
    """In the order they are tried: a slot's from the latest stretch back, then by `seq`, then as written. A place that belongs
    to a record isn't turned round, so an older stretch's version still comes first."""
    found: dict[Slot | str, list[Line]] = {}
    for line in lines:
        found.setdefault(line.where, []).append(line)
    def key(line: Line) -> tuple[Fraction, int, Fraction]:
        turned = isinstance(line.where, Slot) or line.where.startswith(("built:", LONG_WORK))
        first = line.seq if line.where is Slot.RETURN or not turned else Fraction(0)
        return first, -src.stretches[line.stretch].order if turned else 0, line.seq

    return {where: tuple(sorted(group, key=key)) for where, group in found.items()}
