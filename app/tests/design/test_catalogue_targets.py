"""What each effect of the catalogue reaches, stays within and counts, against the targets files read as plain JSON."""
from collections import Counter
from collections.abc import Iterable
from functools import cache
from typing import Any

import pytest
from sheet_said import is_list
from test_compile_sheets import raw
from tests.design.design_sheets import compiled

from ashfall_app.design.effects import (BillTarget, CardTarget, ConsumerTarget, CrewTarget, Effect, Event, Flow, Measured,
                                        PersonTarget, PlaceTarget, SceneTarget, SkillTarget, StateTarget, StoreTarget, Target)
from ashfall_app.design.ids import EffectId

pytestmark = pytest.mark.usefixtures("made")

type Said = dict[str, Any]
type Reached = tuple[str, str]


@cache
def table() -> dict[tuple[str, str], list[Said]]:
    out: dict[tuple[str, str], list[Said]] = {}
    for _, r in raw()["targets"]:
        out.setdefault((r["field"], r["phrase"]), []).append(r)
    return out


def row(field: str, phrase: str, rate: str = "", on: str = "") -> Said:
    """The row that names the rate, else the kind of thing, else neither."""
    found = table()[field, phrase]
    named = [r for r in found if rate in r.get("rates", ())] or [r for r in found if on in r.get("on", ())]
    return (named or [r for r in found if "rates" not in r and "on" not in r])[0]


def listed(field: str, phrase: str) -> list[str]:
    return [i for r in table().get((field, phrase), []) for i in r["ids"]]


@cache
def crossing() -> tuple[tuple[str, Said], ...]:
    return tuple((f"{at}/{r['id']}", r) for at, r in raw()["play"] if r.get("crosses"))


def reached(field: str, phrase: str, rate: str = "", on: str = "") -> list[Reached]:
    found = row(field, phrase, rate, on)
    kind, ids = found["kind"], list(found.get("ids", ()))
    if kind in ("when", "none", "top"):
        return []
    if kind == "crosses":
        left = listed("skips", rate)
        ids = [i for i, r in crossing() if r.get("street") not in left and ("rolled" not in ids or r.get("outcomes"))]
    elif kind == "tag":
        ids = [card for tag in ids for card in row("tag", tag)["ids"]]
    if kind in ("card", "tag") or kind == "crosses" and field != "for":
        ids = list(dict.fromkeys(c for i in ids for c in (i, *listed("also", i))))
    kind = "card" if kind in ("crosses", "tag") else kind
    return [(kind, i.rpartition("/")[2] if kind in ("card", "scene") else i) for i in ids]


def named(t: Target) -> Reached:
    match t:
        case CardTarget(): return "card", t.card
        case StoreTarget(): return "store", t.store
        case PersonTarget(): return "person", t.person
        case CrewTarget(): return "crew", t.crew
        case SkillTarget(): return "skill", t.skill
        case PlaceTarget(): return "place", t.place
        case StateTarget(): return "state", t.state
        case SceneTarget(): return "scene", t.beat
        case BillTarget(): return "bill", t.line
        case ConsumerTarget(): return "consumer", t.consumer
        case Event(): return "event", t.name if t.of is None else f"{t.name}:{t.of}"
        case Measured(): return "measured", t.name
        case Flow(): return "flow", t.value


def acted() -> Iterable[tuple[str, Said]]:
    """Each rate and `pays` entry that acts, under its effect's id."""
    for at, r in raw()["rates"]:
        yield f"{at}/{r['id']}", r["acts"]
    for at, r in raw()["play"]:
        for n, p in enumerate(r.get("pays", ())):
            if p["acts"]["on"] != "said":
                yield f"{at}/{r['id']}/pays/{n}", p["acts"]


def costs() -> dict[str, list[Reached]]:
    """What each answer's prices reach, all its cases together."""
    out: dict[str, list[Reached]] = {}
    for _, q in raw()["offers"]:
        left: list[Said] = [q["left"] | {"id": "left"}] if q.get("left") else []
        change: Said = q.get("change") or {"answers": []}
        changed: list[Said] = [c | {"id": f"change/{c['id']}"} for c in change["answers"]]
        answers: list[Said] = [*q["answers"], *changed, *left]
        for a in answers:
            price: Any = a.get("cost") or {}
            prices: list[Said] = [c["cost"] for c in price] if is_list(price) else [price]
            for cost in prices:
                for word in cost:
                    out.setdefault(f"{q['id']}/{a['id']}", []).extend(reached("cost", word))
    return out


def wrong(name: str, e: Effect, acts: Said) -> list[str]:
    of = reached("of", acts["of"], name, acts["on"])
    want = {"reaches": of, "within": reached("scope", acts["scope"], name) if "scope" in acts else [],
            "each": reached("for", acts["for"], name) if "for" in acts else of if acts.get("per") == "each" else []}
    got = {"reaches": e.reaches, "within": e.within, "each": e.each}
    return [f"{name}: {part} {sorted(named(t) for t in got[part])}, the targets files say {sorted(want[part])}"
            for part in want if sorted(named(t) for t in got[part]) != sorted(want[part])]


def test_every_effect_reaches_what_the_targets_files_say() -> None:
    effects = compiled().effects
    found, compared, ids = list[str](), 0, set[EffectId]()
    for text, acts in acted():
        name = EffectId(text)
        found += wrong(name, effects[name], acts)
        compared += len(effects[name].reaches) + len(effects[name].within) + len(effects[name].each)
        ids.add(name)
    prices = dict[str, list[Reached]]()
    for name, e in effects.items():
        if "/cost/" in name:
            prices.setdefault(name.split("/cost/")[0], []).extend(named(t) for t in e.reaches)
            ids.add(name)
    want = costs()
    found += [f"{a}: cost reaches {prices.get(a)}, the targets files say {want.get(a)}" for a in prices.keys() | want.keys()
              if Counter(prices.get(a, [])) != Counter(want.get(a, []))]
    print(f"effects={len(ids)} targets={compared + sum(len(p) for p in prices.values())} wrong={len(found)}")
    assert ids == set(effects) and compared > 4000 and not found, "\n".join(found[:12])
