"""A compiled record turned back into the form sheet_said.py gives the sheet's own."""
from collections.abc import Callable, Mapping
from fractions import Fraction
from typing import Any, TypeGuard

from sheet_said import every, full

from ashfall_app.design.cards import AddTo, BillLine, ByCrew, Card, Crew, Due, EachSeason, Member, Sets
from ashfall_app.design.conditions import ALWAYS, Atom, Cases, Condition, Fact, Join, Not
from ashfall_app.design.effects import (Bound, CardTarget, Cause, Changed, ConsumerTarget, CrewTarget, Effect, Measured, PersonTarget, PlaceTarget,
                                        StateTarget, StoreTarget)
from ashfall_app.design.records import Answer, Beat, Blank, Line, Move, OnInstant, OnStage, PieceTarget, Question, Screen, Slot, StateDef
from ashfall_app.design.sides import listed, words

type Said = dict[str, Any]


def when(tree: Condition) -> Any:
    if isinstance(tree, Atom):
        fact = "" if tree.fact is Fact.STATE else f"{tree.fact.value}:"
        return "atom", f"{fact}{tree.name}{tree.op.value}{'' if tree.against is None else tree.against}"
    if isinstance(tree, Not):
        return "not", when(tree.part)
    parts = [when(p) for p in tree.parts]
    if tree.every:
        return every(*parts)
    return "or", tuple(q for p in parts for q in (p[1] if p[0] == "or" else (p,)))


def cases(found: Cases[Any], key: str, value: Callable[[Any], Any] = lambda v: v) -> list[Said]:
    return [{"when": when(c.when), key: value(c.value)} for c in found]


def sets(given: Sets) -> Said:
    return {str(name): f"{to.by:+d}" if isinstance(to, AddTo) else to.value for name, to in given.items()}


def named(target: Any) -> str:
    match target:
        case CardTarget(): return str(target.card)
        case PersonTarget(): return str(target.person)
        case CrewTarget(): return str(target.crew)
        case StateTarget(): return str(target.state)
        case PlaceTarget(): return str(target.place)
        case ConsumerTarget(): return str(target.consumer)
        case _: return "anyone" if target is None else str(target)


def member(m: Member) -> Any:
    return named(m.who) if m.when is ALWAYS or m.when == ALWAYS else {"person": named(m.who), "when": when(m.when)}


def moves(found: tuple[Move, ...]) -> Said:
    out: Said = {"gives": [], "takes": []}
    for m in found:
        amount = {1: "all"}.get(int(m.amount), "half") if m.part else m.amount
        out["takes" if m.takes else "gives"].append(
            {"when": when(m.when), "what": str(m.store), "amount": amount, "leaves": m.leaves or None, "each": m.each,
             "upto": m.upto.value if isinstance(m.upto, Bound) else m.upto,
             "part": {"of": str(m.store), "share": list(m.inside)} if m.inside else None})
    return out


def costs(found: Cases[tuple[Effect, ...]]) -> list[Said]:
    return cases(found, "cost", lambda effects: {e.of: e.amount for e in effects})


def state(s: StateDef) -> Said:
    return {"id": s.id, "kind": s.kind.value, "values": list(s.values), "start": s.start, "fixed": s.fixed and when(s.fixed),
            "rule": cases(s.rule, "value") if s.rule is not None else None, "hushes": s.hushes is not None, "waits": list(s.waits), "waits_word": s.waits_word or None, "on_board": s.on_board, "mark_of": s.mark_of,
            "goes_out": cases(s.goes_out, "rates", list), "ash": dict(s.ash),
            "odd": s.measured and s.nightly is None,
            "nightly": {"when": when(s.nightly[0]), "stones": s.nightly[1]} if s.nightly else None}


def beat(b: Beat) -> Said:
    lands = (f"card:{b.lands.card}@{b.lands.stage}" if isinstance(b.lands, OnStage) else "now" if isinstance(b.lands, OnInstant)
             else "light" if b.lands.light else "visit")
    return {"id": b.id, "when": when(b.when), "hush": when(b.hush), "lands": lands, "light": b.light, "who": list(b.who), "place": b.place,
            "backdrop": cases(b.backdrop, "picture"), "sets": sets(b.sets), "at_once": b.at_once, "repeats": b.repeats, "light_only": b.light_only, "says": b.says,
            "waits_for": list(b.waits_for), "reopens": [{"when": when(w), "card": c} for w, c in b.reopens],
            "clears": [{"when": when(c.when), "scene": c.scene, "states": list(c.states)} for c in b.clears],
            "bill_from": b.bill_from and when(b.bill_from), "seats": list(b.seats) if isinstance(b.seats, tuple) else b.seats, "heard": list(b.heard), **moves(b.moves),
            "leaves_out": [{"person": p, "when": when(w)} for p, w in b.leaves_out],
            **({"stands": {name: {"spot": spot, **({} if pose is None else {"pose" if name in b.who else "side": pose})}
                           for name, (spot, pose) in b.stands.items()}} if b.stands else {})}


def answer(a: Answer) -> Said:
    return {"id": a.id, "card": list(a.card), "when": when(a.when), "grey": cases(a.greys, "line"), "cost": costs(a.cost),
            "sets": sets(a.sets), "counts": "no" if a.refuses else None, "claimed_by": a.claimed_by, "queues": list(a.queues) or None, **moves(a.gives)}


def changed(on: Changed | None) -> Said | None:
    match on:
        case StoreTarget(store): return {"store": store}
        case CardTarget(card): return {"card": card}
        case PlaceTarget(place): return {"place": place}
        case PersonTarget(person): return {"person": person}
        case None: return None


def question(q: Question) -> Said:
    left = q.left and {"sets": sets(q.left.sets), "soon": q.left.soon, "cost": costs(q.left.cost), **moves(q.left.gives)}
    return {"id": q.id, "when": when(q.when), "who": list(q.who), "place": q.place, "told": q.told, "holds": q.holds,
            "answers": [answer(a) for a in q.answers], "left": left, "pick": q.pick, "again": q.again and when(q.again),
            "change": {"until": when(q.until), "answers": [answer(a) for a in q.changes], "on": changed(q.on)} if q.changes else None}


def effect(e: Effect) -> Said:
    acts = {"on": e.on.value, "of": e.of, "op": e.op.value, "per": None if e.per.value == "standing" else e.per.value,
            "scope": e.scope, "unit": e.unit, "in": (e.held_in and e.held_in.value) or (e.meant and e.meant.value), "every": e.every if e.every != 1 else None, "person": e.person, "leaves": e.leaves}
    return {"when": when(e.when), "amount": "game" if isinstance(e.amount, Measured) else e.amount, "acts": acts}


def shown_as(e: Effect) -> Said | None:
    kind = {CardTarget: "card", PersonTarget: "person", Cause: "word"}
    return {kind[type(e.shown_as)]: e.shown_as.word if isinstance(e.shown_as, Cause) else named(e.shown_as)} if e.shown_as else None


def waited(want: dict[str, Any], acts: Mapping[str, Any], at: str) -> None:
    """A rate's `after` as the catalogue has it: its rate whole, and a card's wait, unless by the stage, at the end of its `when`."""
    after = want["after"]
    if "rate" in after:
        want["after"] = after | {"rate": f"{at}/{after['rate']}"}
    elif acts.get("for") != "stage":
        when = want["when"]
        parts = when[1] if when[0] == "and" else (when,)
        want["when"] = ("and", (*parts, ("not", ("atom", f"days:{after['card']}<{after['days']}"))))


def rate(e: Effect) -> Said:
    return effect(e) | {"id": e.id, "takes_over": list(e.takes_over), "instead_of": list(e.instead_of), "cuts": list(e.cuts), "days": e.days, "sized_hh": e.sized_hh,
                        "cart_days": e.cart_days, "as_they_leave": e.as_they_leave, "no_cap": e.no_cap,
                        "past_floor": e.past_floor, "draws": "new" if e.draws else None, "hurt": e.hurt and e.hurt.value, "clears": e.clears, "head_start": e.head_start, "same_pace": e.same_pace,
                        "from": e.out_of, "pool": e.pool, "shown_as": shown_as(e), "out_as": e.out_as, "claim_as": e.claim_as,
                        "but": list(e.but), "cards": list(e.cards), "in_place_of": e.in_place_of, "first_waits_for": e.first_waits_for,
                        "after": e.after and {k: v for k, v in (("rate", e.after.rate), ("card", e.after.card), ("days", e.after.days)) if v is not None}, "load": e.load and {"rate": e.load.rate, "worth": e.load.worth}, "upto": e.upto.value if isinstance(e.upto, Bound) else e.upto}


def _doer(card: Card) -> Said:
    d = card.doer
    if isinstance(d, ByCrew):
        kind = "crew" if isinstance(d.crew, CrewTarget) else "state" if isinstance(d.crew, StateTarget) else None
        crew = {"kind": kind or ("player" if d.crew else "anyone"), "of": named(d.crew) if kind else None, "slots": d.slots,
                "per": d.per and named(d.per), "with": [member(m) for m in d.along]}
        return {"crew": crew}
    return {"who": {"slots": cases(d.slots, "slots"), "least": d.least, "from": list(d.come), "if_empty": list(d.if_empty),
                    "waits": ("waits", when(d.waits)), "leaves_out": [member(m) for m in d.leaves_out],
                    "with": [member(m) for m in d.along], "alone": list(d.alone), "party_of": list(d.party_of),
                    "held": d.held and when(d.held), "fill": d.fill}}


def _left(c: Card) -> Said:
    return {"crew": {**_doer(c)["crew"], "left": c.left}} if c.left else {}


def flow(items: tuple[tuple[str, Any], ...]) -> list[Said]:
    return [{"what": str(i), "amount": n} for i, n in items]


def drawn(spot: Cases[str]) -> Any:
    """One that always holds was no list."""
    return spot[0].value if len(spot) == 1 and spot[0].when == ALWAYS else cases(spot, "spot")


def card(c: Card) -> Said:
    s = c.standing
    again = c.again if c.again is None or isinstance(c.again, Atom | Not | Join) else (
        f"season:{c.again.season}" if isinstance(c.again, EachSeason) else c.again.value)
    return {
        "id": c.id, "place": c.place, "when": when(c.when), "stages": c.stages, "inputs": cases(c.inputs, "inputs", dict),
        "work_hh": cases(c.work_hh, "work_hh"), "skill": cases(c.skill, "skill"),
        "hours_out": cases(c.hours_out, "hours") if c.hours_out is not None else None,
        "needs": [{"stage": n, "until": when(w)} for n, w in c.needs.items()], "brings": dict(c.brings),
        "pays": [effect(e) | {"stage": n} for e, n in c.pays], "marks": [{"when": when(m.when), "sets": sets(m.sets)} for m in c.marks],
        "outcomes": [{"id": o.id, "when": when(o.when), "odds": cases(o.odds, "odds"), "sets": sets(o.sets)}
                     | ({"worst": True} if o.worst else {}) | ({"harms": True} if o.harms else {}) for o in c.outcomes],
        "odds_known": when(c.odds_known), "setting": [{"state": x.state, "values": cases(x.values, "values", list)} for x in c.settings],
        "kind": "standing" if s else None, "makes": flow(s.makes if s else ()), "takes": flow(s.takes if s else ()),
        "by_itself": s and s.by_itself, **({"load": s.load} if s and s.load is not None else {}), "thins": s and dict(s.thins), **({"meets": {"need": s.meets.need, "gives": [{"hours": g.hours, "when": when(g.when), **({"lit": list(g.lit)} if g.lit else {})} for g in s.meets.gives]}} if s and s.meets else {}), "says_left": s and s.says_left and {"when": when(s.says_left.when), "word": s.says_left.word}, "retired_by": s and s.retired_by and when(s.retired_by),
        "out_of": s and s.out_of, "pool": s and s.pool, "share_to": cases(s.share_to, "card") if s else None,
        "at_once": c.at_once, "at_share": c.at_share, "home_between": c.home_between, "bars": c.bars, "until": c.until and when(c.until),
        "again": again if isinstance(again, str | None) else when(again),
        "takes_over": [{"when": when(w), "card": i} for w, i in c.takes_over], "lands": "light" if c.at_dawn else None,
        "crosses": c.crosses, "street": c.street, "heat": "full" if c.full_heat else None, "at_once": c.at_once,
        "spot": drawn(c.spot), "lesson": c.lesson, "passes": c.passes, "glows": c.glows, "on_tasks": c.on_tasks,
        "practice_hh": c.practice_hh or None, **_doer(c), **_left(c)}


def crew(c: Crew) -> Said:
    return {"crew": c.crew, "when": when(c.when), "lead": c.lead, "members": [member(m) for m in c.members], "size": c.size,
            "hold": list(c.hold), **({"works": list(c.works)} if c.works else {})}


def bill(b: BillLine) -> Said:
    again = b.back
    back = "pay" if again is Due.TURN else "answer" if isinstance(again, str) else list(again) if isinstance(again, tuple) else None
    unpaid = {"sets": sets(b.unpaid_sets), "off": list(b.off), "on": list(b.on), "holds": list(b.holds), **({"lowers": b.lowers} if b.lowers else {})}
    return {"id": b.id, "price": list(b.price), "joins": when(b.joins), "leaves": b.leaves and when(b.leaves),
            "seasons": sorted(b.seasons), "pays": sorted(p.value for p in b.pays), "order": b.order, "unpaid": unpaid, "back": back,
            "sets": sets(b.sets), "after": list(b.after)}


def blank(b: Blank) -> Said:
    if b.people:
        return {"people": [[person, when(there)] for person, there in b.people]}
    return {"source": cases(b.sum, "source", str), "as": b.style or None}


def line(n: Line) -> Said:
    tap = n.tap and ({"name": n.tap.name, "spot": n.tap.spot} if n.tap.name else True)
    return {"id": n.id, "in": n.where.value if isinstance(n.where, Slot) else n.where, "seq": n.seq, "who": n.who,
            "when": when(n.when), "hush": when(n.hush), "text": n.text, "sets": sets(n.sets), "silent": n.silent, "tap": tap, "struck": n.struck, "after_scene": n.after_scene,
            **({"mark": n.mark.value} if n.mark else {}),
            "fills": {k: blank(b) for k, b in n.blanks.items()}}


def _is_mapping(value: object) -> TypeGuard[Mapping[str, object]]:
    return isinstance(value, Mapping)


def _is_tuple(value: object) -> TypeGuard[tuple[Any, ...]]:
    return isinstance(value, tuple)


def fields(found: Mapping[str, object]) -> Any:
    """What a page's record holds: tuples were lists, and cases were cases."""
    def back(value: object, key: str) -> Any:
        if isinstance(value, Atom | Not | Join):
            return when(value)
        if _is_mapping(value):
            return {str(k): back(v, str(k)) for k, v in value.items()}
        if _is_tuple(value):
            if value and hasattr(value[0], "when"):
                return cases(value, {"views": "size", "reached": "text", "became": "text"}.get(key, key), lambda v: list(v) if _is_tuple(v) else v)
            return [back(v, key) for v in value]
        return Fraction(repr(value)) if isinstance(value, float) else value
    return full(back(found, ""))


def screen(s: Screen) -> Any:
    """With what its typed fields hold put back beside the spot it belongs to."""
    out = fields(s.fields) | full({"instead": cases(s.instead, "spot")})
    if s.kind == "scenes":
        out |= {side: cases(words(s.fields[side]), "state") for side in ("day", "morning", "night")
                if isinstance(s.fields.get(side), tuple) and words(s.fields[side])}
        out |= {side: [cases(words(one), "state") for one in listed(s.fields[side])] for side in ("day", "night")
                if any(words(one) for one in listed(s.fields.get(side)) if not isinstance(one, str))}   # a list for each of several pieces
    for side, to in s.goes_with.items():
        what, name = (("person", to.person) if isinstance(to, PersonTarget) else ("piece", to.piece) if isinstance(to, PieceTarget)
                      else ("card", to.card))
        (out[side] if side else out)["with"] = {what: str(name)}
    for side, spot in s.idle.items():
        (out[side] if side else out)["idle"] = spot
    return out
