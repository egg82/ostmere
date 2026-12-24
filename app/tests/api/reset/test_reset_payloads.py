"""The checked-in contract is what the models say, and every example payload in client/fixtures/reset fits it."""
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from ashfall_app.api.game.answers import BookReply, CatchingUp, DayShown, PartyReply, Preview, PreviewReply, Refused, Reply, Shown
from ashfall_app.api.game.spec import document
from tests.api.reset import made
from tests.api.reset.made import MADE, OUT, text

SPEC = Path(__file__).resolve().parents[3] / "client/generated/reset/openapi.json"
REGEN = ("in app/: python -m ashfall_app.api.game.spec > client/generated/reset/openapi.json, then in client/: npm run types, then "
         "in app/: python -m tests.api.reset.made")
REPLIES: tuple[TypeAdapter[Any], ...] = tuple(TypeAdapter(t) for t in (Reply, PartyReply, PreviewReply, BookReply))
BY_KIND = {"party": REPLIES[1], "preview": REPLIES[2], "book": REPLIES[3], "day": TypeAdapter(DayShown)}
type Json = dict[str, Json] | list[Json] | str | int | float | bool | None
FILES = sorted(p.relative_to(OUT).with_suffix("").as_posix() for p in OUT.rglob("*.json"))


def loaded(name: str) -> dict[str, Any]:
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def read(raw: dict[str, Any]) -> BaseModel:
    return BY_KIND.get(raw["kind"], REPLIES[0]).validate_json(json.dumps(raw))


def shown(name: str) -> Shown:
    got = read(loaded(name))
    assert isinstance(got, Shown)
    return got


def test_the_checked_in_contract_is_the_models():
    kept = json.loads(SPEC.read_text(encoding="utf-8"))
    assert {"View", "Card", "ActRequest", "CatchingUp"} <= set(kept["components"]["schemas"])
    assert kept == document(), REGEN


def test_a_field_name_has_one_type():
    def kind(p: dict[str, Any]) -> str:
        if "anyOf" in p:
            return "|".join(sorted(kind(x) for x in p["anyOf"] if x.get("type") != "null"))
        if "allOf" in p:
            return kind(p["allOf"][0])
        return p.get("$ref") or (f"[{kind(p['items'])}]" if p.get("type") == "array" else str(p.get("type")))

    types: dict[str, set[str]] = {}
    for schema in json.loads(SPEC.read_text(encoding="utf-8"))["components"]["schemas"].values():
        for field, p in schema.get("properties", {}).items():
            if field != "kind":
                types.setdefault(field, set()).add(kind(p))
    assert len(types) > 150
    assert {f: t for f, t in types.items() if len(t) > 1} == {}


def test_there_is_a_file_for_each_payload():
    assert FILES == sorted(MADE) and len(FILES) > 15


@pytest.mark.parametrize("name", FILES)
def test_a_payload_fits_and_is_the_one_made(name: str):
    read(loaded(name))
    assert (OUT / f"{name}.json").read_text(encoding="utf-8") == text(name), REGEN


@pytest.mark.parametrize("name", FILES)
def test_an_unknown_field_is_refused(name: str):
    raw = loaded(name)
    with pytest.raises(ValidationError, match="Extra inputs"):
        read({**raw, "later": "x"})


def test_an_unknown_field_deep_in_a_view_is_refused():
    raw = loaded("thirty_cards")
    raw["view"]["cards"][3]["stages"][0]["needs"] = "x"
    with pytest.raises(ValidationError, match="Extra inputs"):
        read(raw)


def test_the_hard_cases_are_in_the_payloads():
    scene = shown("scene_45_lines").view.scene
    assert scene is not None and len(scene.lines) == 45
    assert any(x.tap for x in scene.lines) and any(x.struck for x in scene.lines) and max(len(x.text) for x in scene.lines) >= 400
    names = [x.name for x in scene.lines if x.person == "p03"]
    assert names[0] != names[1]
    first = shown("questions").view.questions[0]
    blocked = [a.blocked for a in first.answers]
    assert [b is not None and b.reason is not None for b in blocked] == [False, False, True]
    assert [b is not None and bool(b.short) for b in blocked] == [False, True, False]
    assert len(shown("thirty_cards").view.cards) == 30
    assert sum(c.share for c in shown("largest_mix").view.bar.claims) > 10_000
    assert any(p.became for p in shown("places").view.places)
    assert len(shown("forty_people").view.people) == 40
    assert isinstance(read(loaded("catching_up")), CatchingUp) and isinstance(read(loaded("preview")), Preview)
    stale = read(loaded("refused/stale"))
    assert isinstance(stale, Refused) and stale.view is not None


def test_a_store_whose_sources_are_off_is_not_written(monkeypatch: pytest.MonkeyPatch):
    good = shown("quiet").view
    first = good.stores[0]
    bad = first.model_copy(update={"sources": first.sources[1:]})
    monkeypatch.setitem(made.MADE, "quiet", lambda: Shown(kind="view", view=good.model_copy(update={"stores": [bad, *good.stores[1:]]})))
    with pytest.raises(ValueError, match="quiet.*buttons"):
        text("quiet")


def test_no_payload_holds_an_unfilled_blank():
    texts = [(OUT / f"{n}.json").read_text(encoding="utf-8") for n in FILES]
    assert all('": "' in t for t in texts)
    assert [n for n in FILES for v in strings(unworded(loaded(n))) if "{" in v] == []
    assert any("{" in v for v in strings(loaded("scene_taps"))), "a blank in the page's own words is seen when it isn't set aside"


def unworded(x: Json) -> Json:
    """`x` without the page's own words, whose blanks the page fills."""
    if isinstance(x, dict):
        return {k: unworded(v) for k, v in x.items() if k != "own_words"}
    return [unworded(v) for v in x] if isinstance(x, list) else x


def strings(x: Json) -> list[str]:
    if isinstance(x, dict):
        return [s for v in x.values() for s in strings(v)]
    if isinstance(x, list):
        return [s for v in x for s in strings(v)]
    return [x] if isinstance(x, str) else []
