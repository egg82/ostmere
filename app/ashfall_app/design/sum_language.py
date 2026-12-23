"""The sum language a blank is worked out in (content/reset/sheets/format.md, "Sums"): a sum's text to a tree. The compile step
and tools/reset_sheets both parse with this; the running game holds only trees."""
import math
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from .sum_index import Bad, Index, split_at

TOKEN = re.compile(r"\s*(?:(?P<ref>[A-Za-z_]\w*:[A-Za-z0-9_][\w\-./]*(?:\*all)?(?:@!?\w+(?:=\w+)?)*)|(?P<num>\d+(?:\.\d+)?)"
                   r"|(?P<word>[A-Za-z_]\w*)|(?P<op>[-+*/(),]))")
FUNCS: dict[str, Callable[..., Any]] = {"min": min, "max": max, "round": round, "up": math.ceil, "down": math.floor, "abs": abs}
OPS = (("+", "-"), ("*", "/"))


@dataclass(frozen=True)
class Num:
    text: str
    """As written: `Fraction` reads it exactly."""


@dataclass(frozen=True)
class Assume:
    """One `@`: `name` is None for a party of `value`, else a state, `stage` or `sent`."""

    name: str | None
    value: str | int | bool


@dataclass(frozen=True)
class Ref:
    kind: str
    parts: tuple[str, ...]
    """What follows the colon: (stretch, rate), (card, item), (question, answer, item) or one name. None for `away`."""
    text: str
    """As written, for reports. Nothing at run time reads it."""
    whole: bool = False
    """`*all`: every stage together."""
    assume: tuple[Assume, ...] = ()


@dataclass(frozen=True)
class Count:
    state: str


@dataclass(frozen=True)
class Say:
    """The state's value as its word in ui-words."""

    state: str


@dataclass(frozen=True)
class Minus:
    part: "Node"


@dataclass(frozen=True)
class Calc:
    op: str
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Call:
    name: str
    args: tuple["Node", ...]


type Node = Num | Ref | Count | Say | Minus | Calc | Call


def nodes(node: Node) -> Iterator[Node]:
    """Every node of a tree, itself first."""
    yield node
    match node:
        case Minus():
            yield from nodes(node.part)
        case Calc():
            yield from nodes(node.left)
            yield from nodes(node.right)
        case Call():
            for arg in node.args:
                yield from nodes(arg)
        case _:
            pass


def _ref(text: str) -> Ref:
    bare, assumed = split_at(text)
    kind, _, arg = bare.partition(":")
    name = arg.removesuffix("*all")
    return Ref(kind, tuple(name.split("/", 1) if kind == "rate" else name.split(".")) if name else (), text,
               arg != name, tuple(_assume(a) for a in assumed))


def _assume(text: str) -> Assume:
    if text.isdigit():
        return Assume(None, int(text))
    name, _, value = text.lstrip("!").partition("=")
    return Assume(name, int(value) if value.isdigit() else value or not text.startswith("!"))


def _tokens(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    at = 0
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m or not m.lastgroup:
            raise Bad(f"cannot read {text[at:]!r}")
        out.append((m.lastgroup, m[m.lastgroup]))
        at = m.end()
    return [*out, ("end", "")]


class _Reader:
    def __init__(self, text: str, index: Index) -> None:
        self.text, self.index = text, index
        self.tokens = _tokens(text)
        self.i = 0

    def peek(self) -> str:
        return self.tokens[self.i][1]

    def take(self, value: str | None = None) -> tuple[str, str]:
        kind, v = self.tokens[self.i]
        if value is not None and v != value:
            raise Bad(f"expected {value!r} at {v!r} in {self.text!r}")
        self.i += 1
        return kind, v

    def expr(self, level: int = 0) -> Node:
        if level == len(OPS):
            return self.factor()
        node = self.expr(level + 1)
        while self.peek() in OPS[level]:
            op = self.take()[1]
            node = Calc(op, node, self.expr(level + 1))
        return node

    def factor(self) -> Node:
        kind, v = self.take()
        if kind == "num":
            return Num(v)
        if v == "-":
            return Minus(self.factor())
        if v == "(":
            node = self.expr()
            self.take(")")
            return node
        if kind == "ref":
            return self.ref(v)
        if kind == "word":
            return self.call(v) if v in FUNCS else self.name(v)
        raise Bad(f"unexpected {v!r} in {self.text!r}")

    def ref(self, v: str) -> Node:
        if not v.startswith("say:"):
            self.index.check(v)
            return _ref(v)
        state = v[4:]
        if state not in self.index.states or self.index.states[state]["kind"] != "choice":
            raise Bad(f"say: needs a choice, not {state}")
        if len(self.tokens) != 2:
            raise Bad("say: stands alone")
        return Say(state)

    def call(self, name: str) -> Node:
        self.take("(")
        args = [self.expr()]
        while self.peek() == ",":
            self.take()
            args.append(self.expr())
        self.take(")")
        if (name in ("min", "max")) != (len(args) > 1):
            raise Bad(f"{name} has the wrong number of arguments")
        return Call(name, tuple(args))

    def name(self, v: str) -> Node:
        if v == "away":
            return _ref(v)
        if v not in self.index.states:
            raise Bad(f"unknown name {v}")
        if self.index.states[v]["kind"] != "count":
            raise Bad(f"{v} is not a count")
        return Count(v)


def parse(text: str, index: Index) -> Node:
    """The sum as a tree, every name in it looked up. Raises Bad."""
    reader = _Reader(text.rstrip(), index)
    node = reader.expr()
    if reader.tokens[reader.i][0] != "end":
        raise Bad(f"left over {reader.peek()!r} in {text!r}")
    return node
