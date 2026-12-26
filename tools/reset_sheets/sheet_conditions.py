"""The build sheets' condition language: parse a `when` string, list the names it reads, and test it against a run.

    always | seen:K1 | waits:K1 | begun:card | done:card | stage:card>=2 | open:offer | days:K1>=3 | visited:card>=7 | sign:K1>=3 | sent:card=person | party:card>=3
    state | state=value | state>=3 | !x | a & b | a | b | (...)
"""
from __future__ import annotations

import functools
import operator
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Protocol

TOKEN = re.compile(r"\s*(?:(?P<sym>[&|!()](?!=))|(?P<atom>[A-Za-z_][\w.\-]*(?::[A-Za-z_][\w.\-]*)?)"
                   r"(?:\s*(?P<op>!=|>=|<=|=|<|>)\s*(?P<val>[\w.\-]+))?)")
OPS: dict[str, Callable[[int, int], bool]] = {">=": operator.ge, "<=": operator.le, "<": operator.lt, ">": operator.gt}
KINDS = ("seen", "waits", "begun", "done", "stage", "open", "days", "visited", "sign", "sent", "party")
NUMBERS = ("stage", "days", "visited", "sign", "party")


class BadCondition(ValueError):
    """The text is not in the language."""


class Run(Protocol):
    """What a condition asks of a run."""

    def value(self, kind: str, name: str) -> str | int | bool | list[str] | None: ...


@dataclass(frozen=True)
class Atom:
    kind: str
    """One of KINDS, or `state`."""
    name: str
    op: str | None = None
    val: str | None = None

    def holds(self, run: Run) -> bool:
        got = run.value(self.kind, self.name)
        if self.op is None:
            return bool(got)
        assert self.val is not None
        if isinstance(got, list):
            return (self.val in got) == (self.op == "=")
        if self.op in ("=", "!="):
            return (str(got) == self.val) == (self.op == "=")
        return got is not None and OPS[self.op](int(got), int(self.val))


@dataclass(frozen=True)
class Not:
    part: "Node"

    def holds(self, run: Run) -> bool:
        return not self.part.holds(run)


@dataclass(frozen=True)
class Join:
    every: bool
    parts: tuple["Node", ...]

    def holds(self, run: Run) -> bool:
        return (all if self.every else any)(p.holds(run) for p in self.parts)


Node = Atom | Not | Join
ALWAYS = Join(True, ())


def _tokens(text: str) -> list[str | Atom]:
    out: list[str | Atom] = []
    at = 0
    text = text.rstrip()
    while at < len(text):
        m = TOKEN.match(text, at)
        if m is None:
            raise BadCondition(f"can't read {text[at:]!r} in {text!r}")
        out.append(m["sym"] or _atom(m["atom"], m["op"], m["val"], text))
        at = m.end()
    return out


def _atom(word: str, op: str | None, val: str | None, text: str) -> Atom:
    kind, _, name = word.rpartition(":")
    if kind and kind not in KINDS:
        raise BadCondition(f"{kind!r} is not one of {KINDS} in {text!r}")
    if kind in NUMBERS and op not in OPS:
        raise BadCondition(f"{kind} needs a number in {text!r}")
    if op in OPS and not (val or "").isdigit():
        raise BadCondition(f"{op} needs a number in {text!r}")
    return Atom(kind or "state", name, op, val)


@functools.lru_cache(maxsize=None)
def parse(text: str) -> Node:
    """The condition as a tree. Raises BadCondition."""
    if text.strip() == "always":
        return ALWAYS
    tokens = _tokens(text)
    node, rest = _either(tokens, text)
    if rest:
        raise BadCondition(f"left over {rest} in {text!r}")
    return node


def _either(tokens: list[str | Atom], text: str) -> tuple[Node, list[str | Atom]]:
    return _joined(tokens, text, "|", _both)


def _both(tokens: list[str | Atom], text: str) -> tuple[Node, list[str | Atom]]:
    return _joined(tokens, text, "&", _one)


def _joined(tokens: list[str | Atom], text: str, sign: str,
            inner: Callable[[list[str | Atom], str], tuple[Node, list[str | Atom]]]) -> tuple[Node, list[str | Atom]]:
    node, tokens = inner(tokens, text)
    parts = [node]
    while tokens and tokens[0] == sign:
        node, tokens = inner(tokens[1:], text)
        parts.append(node)
    return (parts[0] if len(parts) == 1 else Join(sign == "&", tuple(parts))), tokens


def _one(tokens: list[str | Atom], text: str) -> tuple[Node, list[str | Atom]]:
    if not tokens:
        raise BadCondition(f"ends too soon: {text!r}")
    head, rest = tokens[0], tokens[1:]
    if isinstance(head, Atom):
        return head, rest
    if head == "!":
        node, rest = _one(rest, text)
        return Not(node), rest
    if head == "(":
        node, rest = _either(rest, text)
        if rest and rest[0] == ")":
            return node, rest[1:]
    raise BadCondition(f"brackets or signs don't match in {text!r}")


def atoms(node: Node) -> Iterator[Atom]:
    """Every name the condition reads."""
    if isinstance(node, Atom):
        yield node
    elif isinstance(node, Not):
        yield from atoms(node.part)
    else:
        for part in node.parts:
            yield from atoms(part)
