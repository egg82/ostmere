"""A made-up town, a few records each, written as the sheets write them and compiled by the sheets' own step. Nothing here is
from the story: ids are invented."""
from collections.abc import Collection, Mapping
from dataclasses import replace
from typing import Any

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.page import KINDS, Pages
from ashfall_app.design.compile.source import Json, Source
from ashfall_app.design.conditions import ALWAYS, Case, Condition, Fact, Name, Value
from ashfall_app.design.effect_sheets import by_kind, known
from ashfall_app.design.effects import On
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PersonId, PlaceId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.design.targets import Targets
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.drawn import Light, Picture
from ashfall_app.game.town import picture
from ashfall_app.game.town.now import Now
from tests.economy.small import card, rate, small
from tests.economy.towns import facts_of

STRETCHES = ("i-1", "i-2", "i-3")
type Rows = list[tuple[str, Json]]


def spot(name: str, holds: int, at: tuple[int, int] = (10, 20), row: tuple[int, int] | None = (30, 0), where: str = "town") -> Json:
    out: Json = {"id": name, "picture": where, "at": list(at), "holds": holds, "during": "i-3 only"}
    return out | ({"row": list(row)} if row else {})


def side(at: str, pose: str = "stands", **more: object) -> Json:
    return {"at": "words", "pose": pose, "spot": at, **more}


def person(name: str, day: Json | None, night: Json | None = None, when: str = "always", at: str = "i-1", **more: object) -> tuple[str, Json]:
    return at, {"person": name, "when": when, "day": day, "night": night, "job": "", "sprite": "", **more}


def thing(name: str, at: str | list[Json], when: str = "always", piece: str | None = None, day: str | None = "seen", night: str | None = "seen",
          stretch: str = "i-1", **more: object) -> tuple[str, Json]:
    return stretch, {"id": name, "spot": at, "when": when, "day": day, "night": night, "piece": piece or name, "art": "", **more}


def shows(record: str, day: str | list[str] | list[Json] | None, night: str | list[str] | list[Json] | None = None) -> Json:
    """A row of scenes.jsonl: `record` is `<stretch>/<id>`."""
    return {"record": record, "day": day, "night": night, "fit": "best", "wants": None}


def file(piece: str, state: str, name: str, frames: int | None = None, ms: int | None = None, **more: str) -> Json:
    """A row of files.jsonl."""
    return {"piece": piece, "state": state, "file": name, "frames": frames, "ms": ms, **more}


def one(name: str, size: str = "960 x 832; the views below are its top left corner") -> Json:
    return {"picture": name, "shows": "words for people", "size": size, "states": []}


def rate_row(name: str) -> tuple[str, Json]:
    """A row of rates.jsonl, as far as a record that names it asks."""
    stretch, _, ident = name.partition("/")
    return stretch, {"id": ident}


def town(people: Rows = [], spots: list[Json] = [], scene: Rows = [], pages: list[Json] | None = None,
         poses: list[Json] | None = None, scenes: list[Json] = [], states: list[str] = [],
         pictures: list[Json] | None = None, jobs: Mapping[str, str | None] = {}, files: list[Json] = [],
         rates: Mapping[str, Condition] = {}) -> Catalogue:
    """The catalogue: everybody's `stands` is shown by the state `standing`, unless `poses` says otherwise. A pose's row is
    the piece's where the record has one. `jobs` are cards, oldest first, each with its spot."""
    if poses is None:
        poses = [{"person": r.get("piece") or r["person"], "pose": s["pose"], "state": f"is {s['pose']}", "fit": "best", "wants": None}
                 for _, r in people for s in (r["day"], r["night"]) if s]
    pages = pages if pages is not None else [{"place": "town", "name": "Town", "opens": "always", "picture": "town"}]
    rows: dict[str, Rows] = {kind: [] for kind in KINDS}
    rows |= {"play": [("i-1", {"id": name}) for name in jobs], "rates": [rate_row(name) for name in rates]}
    rows |= {
        "stretch": [(s, {"id": s, "opens": "always", "ends": "always"}) for s in STRETCHES],
        "states": [("i-1", {"id": s, "kind": "choice", "values": [], "about": ""}) for s in states],
        "people": people, "scene": scene, "spots": [("", s) for s in spots], "pages": [("", p) for p in pages],
        "pictures": [("", p) for p in (pictures if pictures is not None else [one("town"), one("post", "480 x 288")])],
        "poses": [("", p) for p in poses], "scenes": [("", s) for s in scenes], "files": [("", f) for f in files],
    }
    source = Source(rows, Targets((), known(by_kind({}))))
    book = Pages(source)
    screens, roster = book.all(), book.roster()
    assert not source.problems, source.problems
    cards = {CardId(n): replace(card(n), spot=(Case(ALWAYS, at),) if at else ()) for n, at in jobs.items()}
    kept = {StateId(s): StateDef(StateId(s), StateKind.CHOICE, (), None, None) for s in states}
    burn = [rate(name, On.NEED, "dry_wood", 1, when=when) for name, when in rates.items()]
    return replace(small(*burn), screens=screens, people=roster, cards=cards, states={**small().states, **kept})


def facts(made: Catalogue, **state: Value) -> KeptFacts:
    known_: dict[Name, Value] = {(Fact.OPENED, s): True for s in STRETCHES}
    for name, value in state.items():
        fact, _, ident = name.partition("__")
        known_[(Fact(fact), ident)] = value
    return facts_of(made, known_)


def look(made: Catalogue, *, light: Light = Light.DAY, page: str = "town", scene: Collection[str] = (),
         running: Mapping[str, Collection[str]] | None = None, now: Now = Now(), **state: Value) -> Picture | None:
    now = replace(now, scene=tuple(PersonId(p) for p in scene), running={PersonId(p): tuple(CardId(c) for c in cards) for p, cards in (running or {}).items()})
    return picture(made, facts(made, **state), PlaceId(page), light, now)


def where(made: Catalogue, **more: Any) -> dict[str, tuple[int, int]]:
    seen = look(made, **more)
    assert seen is not None
    return {str(f.person): (f.x, f.y) for f in seen.figures}


def things(made: Catalogue, **more: Any) -> list[str]:
    seen = look(made, **more)
    assert seen is not None
    return [p.piece for p in seen.pieces]
