"""The sum language a blank is worked out in (content/reset/sheets/format.md, "Sums"): a sum's text to a tree.

A tree is ("num", n), ("ref", s), ("state", s), ("say", s), ("neg", x), ("op", o, a, b) or ("call", f, [args]).
"""
from __future__ import annotations

import math
import re
from typing import Any

from sums.index import Bad, Index

TOKEN = re.compile(r"\s*(?:(?P<ref>[A-Za-z_]\w*:[A-Za-z0-9_][\w\-./]*(?:\*all)?(?:@!?\w+(?:=\w+)?)*)|(?P<num>\d+(?:\.\d+)?)"
                   r"|(?P<word>[A-Za-z_]\w*)|(?P<op>[-+*/(),]))")
FUNCS: dict[str, Any] = {"min": min, "max": max, "round": round, "up": math.ceil, "down": math.floor, "abs": abs}
OPS = (("+", "-"), ("*", "/"))

Node = tuple[Any, ...]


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
            node = ("op", op, node, self.expr(level + 1))
        return node

    def factor(self) -> Node:
        kind, v = self.take()
        if kind == "num":
            return "num", float(v)
        if v == "-":
            return "neg", self.factor()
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
            return "ref", v
        state = v[4:]
        if state not in self.index.states or self.index.states[state]["kind"] != "choice":
            raise Bad(f"say: needs a choice, not {state}")
        if len(self.tokens) != 2:
            raise Bad("say: stands alone")
        return "say", state

    def call(self, name: str) -> Node:
        self.take("(")
        args = [self.expr()]
        while self.peek() == ",":
            self.take()
            args.append(self.expr())
        self.take(")")
        if (name in ("min", "max")) != (len(args) > 1):
            raise Bad(f"{name} has the wrong number of arguments")
        return "call", name, args

    def name(self, v: str) -> Node:
        if v == "away":
            return "ref", v
        if v not in self.index.states:
            raise Bad(f"unknown name {v}")
        if self.index.states[v]["kind"] != "count":
            raise Bad(f"{v} is not a count")
        return "state", v


def parse(text: str, index: Index) -> Node:
    """The sum as a tree, every name in it looked up. Raises Bad."""
    reader = _Reader(text.rstrip(), index)
    node = reader.expr()
    if reader.tokens[reader.i][0] != "end":
        raise Bad(f"left over {reader.peek()!r} in {text!r}")
    return node
