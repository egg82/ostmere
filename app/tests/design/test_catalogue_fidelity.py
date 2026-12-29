"""The compiled catalogue says what the sheets say: every record of every kind, field by field, against the plain JSON."""
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from functools import cache
from typing import Any

import pytest
import sheet_back as back
from sheet_said import condition, every, full, is_list, is_record, leaves, said, tally
from test_compile_sheets import raw
from tests.design.design_sheets import compiled

from ashfall_app.design.effects import Effect
from ashfall_app.design.ids import EffectId
from tests.design.opening import opening_kinds
from tests.design.town.map_kind import maps

pytestmark = pytest.mark.usefixtures("made")

type Said = dict[str, Any]
type Pair = tuple[str, Said, Said]
"""A record's name, what the sheet says and what the catalogue says."""

ACTS = ["i", "ii", "iii", "iv", "v"]
TALK = {"chatter", "nag", "journal", "screen"}
PAGE = ("scene", "screen", "spots", "pictures", "pieces", "ui-words", "pages", "handover", "sum-names", "poses", "scenes", "files")


@cache
def order() -> list[str]:
    def place(at: str) -> tuple[int, int]:
        act, _, n = at.partition("-")
        return {"the-close": (5, 99), "after-the-ending": (6, 0)}.get(at) or (ACTS.index(act) + 1, int(n))
    return sorted((at for at, _ in raw()["stretch"]), key=place)


def in_order(kind: str, latest_first: bool = False) -> list[tuple[str, Said]]:
    return sorted(raw()[kind], key=lambda r: (order().index(r[0]) + 1) * (-1 if latest_first else 1) if r[0] else 0)


def gate(at: str) -> Any:
    """What the compile puts before each record of a stretch."""
    return "atom", f"opened:{at}"


@cache
def shuts(field: str, name: str) -> list[Any]:
    return [("not", condition(c["when"])) for _, r in in_order("stretch") for c in r.get("closes", ()) if name in c.get(field, ())]


@cache
def hushes(after: str = "") -> list[Any]:
    """The bars of the states that hush: those of the stretches after `after`, or all of them."""
    return [("not", ("atom", r["id"])) for s, r in in_order("states")
            if r.get("hushes") and (not after or order().index(after) < order().index(s))]


def over(at: str, name: str) -> list[Any]:
    """What ends a record of a stretch that carries things over: the stretch's end, or its own row's `until`."""
    until = [r["until"] for s, r in raw()["carried"] if (s, r["id"]) == (at, name) and "until" in r]
    carries = any(s == at for s, _ in raw()["carried"])
    return [("not", condition(end)) for end in (until or [r["ends"] for s, r in raw()["stretch"] if s == at])[:1] if carries]


def own(at: str, got: Any, bars: Iterable[Any], name: str = "") -> Any:
    """The record's own condition: the stretch's part in front, and behind it the later stretches' bars and what ends it, are checked and
    taken off. `name` is a card's, a rate's or a scene record's."""
    found, front, behind = (list(every(c)[1]) if every(c)[0] == "and" else [c] for c in (got, gate(at), every(*bars, *over(at, name))))
    assert found[:len(front)] == front and found[len(found) - len(behind):] == behind, at
    return every(*found[len(front):len(found) - len(behind)])


def opened_by(at: str, got: Any) -> Any:
    """The record's own condition, without the stretch's part in front."""
    first, *rest = every(got)[1]
    assert first == gate(at), at
    return every(*rest)


@cache
def targets() -> dict[tuple[str, str], list[Said]]:
    out: defaultdict[tuple[str, str], list[Said]] = defaultdict(list)
    for _, r in raw()["targets"]:
        out[r["field"], r["phrase"]].append(r)
    return dict(out)


def target(field: str, phrase: str, rate: str = "") -> Said:
    found = targets().get((field, phrase), [])
    none: Said = {}
    return next((r for r in found if rate in r.get("rates", ())), next((r for r in found if "rates" not in r), none))


def with_stores(record: Said) -> Said:
    for key in ("gives", "takes"):
        for g in record.get(key, ()):
            g.pop("source", None)
            g["what"] = g.get("part", {"of": g["what"]})["of"]
            row = target("gift", g["what"]) or target("of", g["what"]) or {"ids": [g["what"]]}
            g["what"], = row["ids"]
            g |= {"upto": row["upto"]} if "upto" in row else {}
    return record


@cache
def rate_homes() -> dict[str, str]:
    """The first stretch with a rate of each id."""
    return {r["id"]: at for at, r in reversed(raw()["rates"])}


def whole_rate(name: str) -> str:
    """A rate's id with its stretch, which another record may leave out."""
    return name if "/" in name else f"{rate_homes()[name]}/{name}"


def counting(r: Said, at: str = "") -> Said:
    """What a word of `acts` adds to its `when`. A `for` is checked by what it counts and not by its word."""
    held = [target(w, r["acts"].get(w, ""), at) for w in ("scope", "for")]
    more = [condition(" | ".join(t["ids"])) for t in held if t.get("kind") == "when"]
    joined = every(r.get("when", every()), *more)
    acts = {k: v for k, v in r["acts"].items() if k != "for"}
    return full(r | {"when": joined, "acts": acts, "amount": "game" if r["amount"] == "all" else r["amount"]})


def stretches() -> Iterable[Pair]:
    for (_, r), s in zip(in_order("stretch"), compiled().stretches, strict=True):
        plain = {k: v for k, v in said("stretch", r).items() if k != "closes"} | {k: condition(r[k]) for k in ("second_day",) if k in r}
        yield s.id, plain, full({"id": s.id, "opens": back.when(s.opens), "ends": back.when(s.ends), "drops_waiting": s.drops_waiting,
                                 "second_day": s.second_day and back.when(s.second_day), "light": back.cases(s.light, "light")})


def states() -> Iterable[Pair]:
    for (_, r), s in zip(in_order("states"), list(compiled().states.values())[:len(raw()["states"])], strict=True):
        yield s.id, said("states", ({"start": 0} if r["kind"] == "count" else {}) | r), full(back.state(s))


def beats() -> Iterable[Pair]:
    for (at, r), b in zip(in_order("beats"), compiled().beats.values(), strict=True):
        got = back.beat(b)
        want = with_stores(said("beats", r)) | {"hush": every(*hushes(at))}
        yield b.id, full(want), full(got | {"when": own(at, got["when"], ())})


def offers() -> Iterable[Pair]:
    for (at, r), q in zip(in_order("offers"), compiled().questions.values(), strict=True):
        got, want, bars = back.question(q), said("offers", r), shuts("offers", q.id)
        parts = [*want["answers"], *want.get("change", {}).get("answers", ())]
        for a in (*parts, want.get("left", {})):
            with_stores(a)
        for a in parts:
            a |= {"claimed_by": f"{at}/{a['claimed_by']}"} if "claimed_by" in a else {}
            a |= {"counts": "no"} if a["id"] == "no" else {}
        if bars and "change" in want:
            want["change"]["until"] = every(want["change"].get("until", every()), *bars)
        if bars and "again" in want:
            want["again"] = every(condition(want["again"]), *bars)
        elif "again" in want:
            want["again"] = condition(want["again"])
        yield q.id, want, full(got | {"when": own(at, got["when"], bars)})


def play() -> Iterable[Pair]:
    for (at, r), c in zip(in_order("play"), compiled().cards.values(), strict=True):
        bars, got = shuts("cards", c.id), back.card(c)
        yield c.id, _card(r, bars), full(got | {"when": own(at, got["when"], bars, c.id)})


def _card(r: Said, bars: list[Any]) -> Said:
    want = said("play", r)
    want["pays"] = [counting({k: v for k, v in p.items() if k not in ("what", "from")}) for p in want.get("pays", ())
                    if p["acts"]["on"] != "said"]
    if "needs" in want:
        stages = dict.fromkeys(n["stage"] for n in want["needs"])
        want["needs"] = [{"stage": s, "until": every(*(n["until"] for n in want["needs"] if n["stage"] == s))} for s in stages]
    if "pool" in want:
        want["pool"] = whole_rate(want["pool"])
    if isinstance(r.get("setting"), dict):
        want["setting"] = [want["setting"]]
    again = r.get("again")
    if again and again not in ("night", "tap") and not again.startswith("season:"):
        want["again"] = every(condition(again), *bars)
    who = r.get("who")
    if is_record(who):
        want.pop("crew", None)
        asked = condition(who["waits"]) if "waits" in who else every() if r.get("outcomes") else ("not", every())
        want["who"] |= {"waits": ("waits", asked), "least": want["who"].get("least", 1)}
        always_out = [m["person"] if is_record(m) and "when" not in m else m for m in want["who"].get("leaves_out", [])]
        want["who"]["leaves_out"] = always_out + _laid_up(r, who)
    else:
        want.pop("who", None)
        crew = want.setdefault("crew", {"kind": "anyone"})
        if "slots" in crew:
            crew["slots"] = r["crew"]["slots"]
        if "per" in crew:
            crew["per"], = target("per", crew["per"])["ids"]
    return full(want)


def _laid_up(r: Said, who: Said) -> list[str]:
    """EN106, as test_catalogue_walks.py reads it."""
    from test_catalogue_walks import is_walk, named_states
    reads_off = any("second_off" in m["when"] for m in who.get("leaves_out", ()))
    return ["second_off" if s == "second_hurt" and reads_off else s for s in named_states()] if is_walk(r) else []


def counted(people: Any) -> back.Said:
    scene, but = people["scene"], people["but"]
    who = next(r["who"] for _, r in raw()["beats"] if r["id"] == scene)
    states = {r["id"] for _, r in raw()["states"]}
    whens = {p: f"{p}_is=town | {p}_is=post" if f"{p}_is" in states else "always" for p in who if p not in but}
    less = {b["person"]: b["when"] for b in but if is_record(b)}
    return {"people": [[p, every(condition(w), condition(f"!{less[p]}")) if p in less else condition(w)] for p, w in whens.items()]}


def lines() -> Iterable[Pair]:
    got = {n.id: n for group in compiled().lines.values() for n in group}
    kinds = {r["id"]: r["kind"] for _, r in raw()["states"]}
    sums = {(r["stretch"], r["from"]): r for _, r in raw()["sums"]}
    assert len(got) == len(raw()["lines"])
    for at, r in raw()["lines"]:
        want, made = said("lines", r), back.line(got[r["id"]])
        want.pop("leads", None)  # worked out where it isn't written: test_catalogue_leads.py
        for name, fill in r.get("fills", {}).items():
            if isinstance(fill, dict) and "people" in fill:
                want["fills"][name] = counted(fill["people"])
                continue
            row = sums[at, fill["from"]] if isinstance(fill, dict) else {"source": f"say:{fill}" if kinds.get(fill) == "choice" else fill}
            want["fills"][name] = said("sums", {k: v for k, v in row.items() if k in ("source", "as")})
        talk = r["in"] in TALK
        bars = shuts("talk", at) if talk else []
        want |= {"hush": every(*hushes())} if talk or r["in"] == "return" and r["seq"] != 3 else {}
        slot = talk or r["in"] in ("goal", "raid", "return")
        known = r["in"].startswith(("person:", "long_work:"))   # it opens with its stretch, and nothing ends it
        yield r["id"], full(want), full(made | {"when": own(at, made["when"], bars) if slot else opened_by(at, made["when"]) if known else made["when"]})


def rates() -> Iterable[Pair]:
    effects = compiled().effects
    assert len(raw()["rates"]) == sum(1 for i in effects if i.count("/") == 1)
    for at, r in raw()["rates"]:
        name = f"{at}/{r['id']}"
        got, want = back.rate(effects[EffectId(name)]), counting(said("rates", r), name)
        want |= {"id": name}
        if "takes_over" in want:
            want["takes_over"] = [whole_rate(i) for i in want["takes_over"]]
        want |= {k: whole_rate(want[k]) for k in ("pool",) if k in want}
        if "after" in want:
            back.waited(want, r["acts"], at)
        if "load" in want:
            want["load"] = {k: whole_rate(v) for k, v in want["load"].items()}
        if (source := want.pop("from", None)) is not None and " " not in source:
            want["from"], = target("of", source).get("ids", [source])
        yield name, want, full(got | {"when": own(at, got["when"], (), r["id"])})


def crews() -> Iterable[Pair]:
    for (at, r), c in zip(in_order("crews", True), compiled().crews, strict=True):
        got = back.crew(c)
        yield f"{at}/{c.crew}", said("crews", r), full(got | {"when": own(at, got["when"], ())})


def people() -> Iterable[Pair]:
    made = [s for s in compiled().screens if s.kind == "people"]
    assert {r["person"] for _, r in raw()["people"]} == set(compiled().people)
    for (at, r), s in zip(in_order("people", True), made, strict=True):
        want = said("people", r)
        for part in ("day", "night"):
            want.get(part, {}).pop("at", None)
        yield f"{at}/{s.id}", want, back.screen(s) | full({"person": s.id, "when": own(at, back.when(s.when), ())})


def bill() -> Iterable[Pair]:
    named = {f"{at}/{r['id']}": r["id"] for kind in ("play", "offers") for at, r in raw()[kind]}
    for (_, r), b in zip(raw()["bill"], compiled().bill, strict=True):
        want = said("bill", r)
        bare: Callable[[list[str]], list[str]] = lambda ids: [named.get(i, i) for i in ids]
        want |= {"price": bare(r["price"]), "after": bare(r.get("after", [])), "seasons": sorted(r["seasons"]), "pays": sorted(r["pays"])}
        want["unpaid"] = want.get("unpaid", {}) | {k: bare(want["unpaid"][k]) for k in ("off", "on") if k in want.get("unpaid", {})}
        if is_list(r["back"]):
            want["back"] = bare(r["back"])
        yield b.id, full({"unpaid": {"sets": {}}} | want | {"sets": r.get("sets", {})}), full(back.bill(b))


def page(kind: str) -> Iterable[Pair]:
    key = {"pages": "place", "pictures": "picture", "handover": "name", "sum-names": "name", "poses": "person", "scenes": "record", "files": "piece"}.get(kind, "id")
    made = [s for s in compiled().screens if s.kind == kind]
    for (at, r), s in zip(in_order(kind), made, strict=True):
        want = said(kind, r)
        same = {x["id"]: a for a, x in raw()[kind]} if kind in ("scene", "screen") else {}
        ids = Counter[str | None](x.get("id") for _, x in raw()[kind])
        shared = {i for i, n in ids.items() if n > 1} if same else set[str | None]()
        for field in ("same_as", "ends", "keeps", "takes_over"):
            if same and field in want:
                listed = want[field] if isinstance(want[field], list) else [want[field]]
                full_names = [i if i.rpartition("/")[2] in shared and "/" in i else
                              f"{at}/{i}" if i in shared else i.rpartition("/")[2] for i in listed]
                want[field] = full_names if isinstance(want[field], list) else full_names[0]
        name = f"{r['kind']}:{r[key].removeprefix(r['kind'] + ':')}" if kind == "ui-words" else f"{at}/{r[key]}" if r[key] in shared else r[key]
        if kind == "scenes":
            bare_id = r[key].rpartition("/")[2]
            name = r[key] if sum(x["id"] == bare_id for _, x in raw()["scene"]) > 1 else bare_id
        assert s.id == name
        opens = want.pop("opens", None)
        want |= {"when": want.pop("when", opens or every())}
        yield name, full(want), full(back.screen(s) | {key: r[key], "when": own(at, back.when(s.when), (), r[key] if kind == "scene" else "") if at else back.when(s.when)})


KINDS: dict[str, Callable[[], Iterable[Pair]]] = {
    "stretch": stretches, "states": states, "beats": beats, "offers": offers, "play": play, "lines": lines, "rates": rates,
    "crews": crews, "people": people, "bill": bill, "maps": lambda: maps(raw()["maps"], compiled()), **{k: lambda k=k: page(k) for k in PAGE},
    **{k: lambda k=k: opening_kinds.KINDS[k](raw()[k], compiled(), raw()["stretch"]) for k in opening_kinds.KINDS}}


def differs(want: Said, got: Said) -> list[str]:
    said_, made = Counter(leaves(want)), Counter(leaves(got))
    return sorted({f"{at}: sheet {v!r}"[:200] for at, v in said_ - made} | {f"{at}: catalogue {v!r}"[:200] for at, v in made - said_})


@pytest.mark.parametrize("kind", KINDS)
def test_every_record_says_what_its_sheet_says(kind: str) -> None:
    compared, wrong, records = [0, 0, 0], list[str](), 0
    for name, want, got in KINDS[kind]():
        records += 1
        compared = [a + b for a, b in zip(compared, tally(want), strict=True)]
        if want != got:
            wrong.append(f"{name} {differs(want, got) or 'order'}")
    print(f"kind={kind} records={records} numbers={compared[0]} conditions={compared[1]} others={compared[2]} wrong={len(wrong)}")
    assert sum(compared) and not wrong, "\n".join(wrong[:12])


def test_every_kind_of_file_is_compared() -> None:
    elsewhere = {"sums", "targets", "acts-vocabulary", "effect-fields", "abilities", "presses"}
    assert set(raw()) == set(KINDS) | elsewhere
    assert [(p.on, p.pieces) for p in compiled().presses] == [(r["on"], (r["asset"],)) for _, r in raw()["presses"]]


def test_an_effect_that_counts_something_says_what() -> None:
    effects: Iterable[Effect] = compiled().effects.values()
    counts = {f"{at}/{r['id']}" for at, r in raw()["rates"] if r["acts"].get("for")}
    whens = {f"{at}/{r['id']}" for at, r in raw()["rates"]
             if target("for", r["acts"].get("for", ""), f"{at}/{r['id']}").get("kind") in ("when", "none")}
    assert counts and counts - whens <= {e.id for e in effects if e.each}
