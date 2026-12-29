"""Nothing in a view can hold a line that hasn't been said, a scene that hasn't been seen or a condition that isn't met.

By shape: each string in it is an id, words, a closed enum or the playing scene's id, and each place that holds a line or a
stage's wait is named here with why it is safe. A new one fails until somebody has said why. By value: what only the save's side
of the view knows doesn't come through `wire_view`."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.spec import document
from ashfall_app.economy.cardlife.odds import percents
from tests.api.reset.view_made import SECRETS, made_view

LINES = {
    "View.home": "played as the page opens", "Scene.lines": "the one scene being played", "End.lines": "on screen",
    "Ended.lines": "this visit's results", "View.talk": "this visit's talk", "BookPage.lines": "written already",
    "View.top_line": "the last line of a scene read to its end",
    "View.stood": "lines that have been on screen",
}
type Json = dict[str, Json] | list[Json] | str | int | float | bool | None
STRINGS = {"Id", "SceneId", "Words"}


def reached(schemas: dict[str, Any], root: str) -> dict[str, dict[str, Any]]:
    """Every named schema that `root` can hold."""
    out: dict[str, dict[str, Any]] = {}
    todo = [root]
    while todo:
        name = todo.pop()
        if name not in out:
            out[name] = schemas[name]
            todo += refs(schemas[name])
    return out


def refs(x: Json) -> list[str]:
    if isinstance(x, dict):
        ref = x.get("$ref")
        own = [ref.split("/")[-1]] if isinstance(ref, str) else []
        return own + [r for v in x.values() for r in refs(v)]
    return [r for v in x for r in refs(v)] if isinstance(x, list) else []


def loose(schemas: dict[str, dict[str, Any]]) -> list[str]:
    """Fields that could hold anything: a bare string, an open object, or no type at all."""
    out: list[str] = []
    for name, schema in schemas.items():
        if schema.get("type") == "object" and schema.get("additionalProperties") is not False:
            out.append(name)
        for field, p in schema.get("properties", {}).items():
            parts = p.get("anyOf", [p])
            for q in [x["items"] if x.get("type") == "array" and "items" in x else x for x in parts]:
                if "const" not in q and "$ref" not in q and q.get("type") not in ("integer", "boolean", "null") and "oneOf" not in q:
                    out.append(f"{name}.{field}")
    return out


def holders(schemas: dict[str, dict[str, Any]], held: str) -> set[str]:
    return {f"{n}.{f}" for n, s in schemas.items() for f, p in s.get("properties", {}).items() if held in refs(p)}


@pytest.fixture(scope="module")
def schemas() -> dict[str, dict[str, Any]]:
    components: Any = document()["components"]
    return reached(components["schemas"], "View")


def test_every_string_says_what_it_holds(schemas: dict[str, dict[str, Any]]):
    assert len(schemas) > 60 and STRINGS <= set(schemas)
    assert loose(schemas) == []
    assert {n for n, s in schemas.items() if s.get("type") == "string" and "enum" not in s} == STRINGS


def test_the_check_sees_a_loose_field():
    planted = {"P": {"type": "object", "additionalProperties": False, "properties": {
        "when": {"type": "string"}, "any": {}, "ok": {"$ref": "#/x/Id"}, "list": {"type": "array", "items": {"type": "string"}}}},
        "Q": {"type": "object", "additionalProperties": True}}
    assert loose(planted) == ["P.when", "P.any", "P.list", "Q"]


def test_lines_scenes_and_waits_are_only_where_they_are_safe(schemas: dict[str, dict[str, Any]]):
    assert holders(schemas, "Line") | holders(schemas, "HomeLine") | holders(schemas, "TalkLine") == {x for x in LINES if not x.startswith("BookPage.")}
    assert holders(schemas, "HomeLine") == {"View.home"}
    assert holders(schemas, "TalkLine") == {"View.talk"}
    assert holders(schemas, "SceneId") == {"Scene.scene_id"}
    assert holders(schemas, "Scene") == {"View.scene"}
    assert schemas["View"]["properties"]["scene"]["anyOf"][0] == {"$ref": "#/components/schemas/Scene"}, "one scene, not a list"


def test_the_books_words_are_a_reply_of_their_own_and_the_view_has_none(schemas: dict[str, dict[str, Any]]):
    components: Any = document()["components"]
    book = reached(components["schemas"], "BookShown")
    assert "BookPage" in book and "BookPage" not in schemas
    assert loose(book) == []
    assert holders(book, "Line") == {x for x in LINES if x.startswith("BookPage.")}


def test_what_the_page_must_not_know_does_not_come_through():
    view = made_view()
    said = wire_view(view).model_dump_json()
    assert "Paint the gate" in said and "Two dry days" in said
    assert [s for s in SECRETS if s in said] == []


def test_a_later_stages_wait_is_dropped_and_the_next_ones_is_kept():
    stages = wire_view(made_view()).cards[0].stages
    assert [len(s.waits) for s in stages] == [0, 1, 0]


def test_an_id_with_no_name_raises():
    view = made_view()
    with pytest.raises(KeyError):
        wire_view(replace(view, names={}))


@pytest.mark.parametrize(("chances", "shown"), [
    ([(1, 50), (49, 50)], (2, 98)), ([(1, 1000), (999, 1000)], (1, 99)), ([(1, 3)] * 3, (34, 33, 33)), ([(1, 1)], (100,)),
    ([(1, 1000), (1, 1000), (998, 1000)], (1, 1, 98)), ([(0, 1), (1, 1)], (0, 100)),
])
def test_odds_never_round_to_never_or_always(chances: list[tuple[int, int]], shown: tuple[int, ...]):
    assert percents(tuple(Fraction(*c) for c in chances)) == shown
