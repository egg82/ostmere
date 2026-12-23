"""Each sum's parsed tree against its text: printed from the tree's own fields it parses to the same tree, and every name and
number the text has is in the tree."""
import re
from collections import Counter
from collections.abc import Iterable
from functools import cache

import pytest
import sheet_model
from design_sheets import SHEETS
from test_compile_sheets import compiled, raw

from ashfall_app.design.sum_index import Index
from ashfall_app.design.sum_language import Assume, Calc, Call, Count, Minus, Node, Num, Ref, Say, nodes, parse

pytestmark = pytest.mark.usefixtures("made")


@cache
def index() -> Index:
    return Index(sheet_model.load(SHEETS), [r for _, r in raw()["ui-words"]], [r["name"] for _, r in raw()["sum-names"]],
                 {r["person"] for _, r in raw()["people"]})


def assumed(a: Assume) -> str:
    if a.name is None:
        return f"@{a.value}"
    if a.value is True or a.value is False:
        return f"@{a.name}" if a.value else f"@!{a.name}"
    return f"@{a.name}={a.value}"


def printed(node: Node) -> str:
    match node:
        case Num():
            return node.text
        case Count():
            return node.state
        case Say():
            return f"say:{node.state}"
        case Minus():
            return f"-{printed(node.part)}"
        case Calc():
            return f"({printed(node.left)} {node.op} {printed(node.right)})"
        case Call():
            return f"{node.name}({', '.join(printed(a) for a in node.args)})"
        case Ref():
            if not node.parts:
                return node.kind
            name = ("/" if node.kind == "rate" else ".").join(node.parts)
            return f"{node.kind}:{name}{'*all' if node.whole else ''}{''.join(assumed(a) for a in node.assume)}"


def bare(node: Node) -> Node:
    """Without the text a reference was written as, which nothing works from."""
    match node:
        case Ref():
            return Ref(node.kind, node.parts, "", node.whole, node.assume)
        case Minus():
            return Minus(bare(node.part))
        case Calc():
            return Calc(node.op, bare(node.left), bare(node.right))
        case Call():
            return Call(node.name, tuple(bare(a) for a in node.args))
        case _:
            return node


def words(texts: Iterable[str]) -> Counter[str]:
    return Counter(w for text in texts for w in re.findall(r"[A-Za-z0-9_]+(?:\.\d+)?", text))


def held(node: Node) -> list[str]:
    """What one node keeps of the text."""
    match node:
        case Num():
            return [node.text]
        case Count():
            return [node.state]
        case Say():
            return ["say", node.state]
        case Call():
            return [node.name]
        case Ref():
            values = [str(a.value) for a in node.assume if not isinstance(a.value, bool)]
            return [node.kind, *node.parts, *(["all"] if node.whole else []), *(a.name for a in node.assume if a.name), *values]
        case _:
            return []


def wrong(text: str, body: Node) -> str | None:
    if bare(parse(printed(body), index())) != bare(body):
        return f"{text}: printed as {printed(body)}, which is another tree"
    kept = words(w for node in nodes(body) for w in held(node))
    if words([text]) != kept:
        return f"{text}: the text has {dict(words([text]) - kept)} more, the tree {dict(kept - words([text]))}"
    return None


def test_every_sum_says_what_its_text_says() -> None:
    sums = compiled().sums
    found = [p for s in sums.values() if (p := wrong(s.id, s.body))]
    print(f"sums={len(sums)} wrong={len(found)}")
    assert len(sums) > 500 and not found, "\n".join(found[:12])
