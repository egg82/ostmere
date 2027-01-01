"""The sheets' condition text as a tree (EN7). The compile step parses each once; the running game holds only trees."""
import re
from collections.abc import Callable

from .conditions import ALWAYS, Atom, Condition, Fact, Join, Not, Op

_TOKEN = re.compile(r"\s*(?:(?P<sym>[&|!()](?!=))|(?P<atom>[A-Za-z_][\w.\-]*(?::[A-Za-z_][\w.\-]*)?)"
                    r"(?:\s*(?P<op>!=|>=|<=|=|<|>)\s*(?P<val>[\w.\-]+))?)")
_PREFIXED = {f.value: f for f in Fact if f not in (Fact.STATE, Fact.OPENED, Fact.DROPPED, Fact.UNPAID, Fact.SET)}
_ORDERINGS = (Op.AT_LEAST, Op.AT_MOST, Op.OVER, Op.UNDER)
_NUMBERS = (Fact.STAGE, Fact.DAYS, Fact.VISITED, Fact.SIGN, Fact.PARTY)
_OPS = {op.value: op for op in Op}
_ATOMS: dict[str, Atom] = {}
"""By an atom's text, which alone says what it is: the sheets write the same few thousand over and over. One that can't be
read is never kept, so its fault names the condition it is in."""

type _Token = tuple[int, str | Atom]


class BadCondition(ValueError):
    """The text is not in the language. `at` is the offset in `text` where reading stopped."""

    def __init__(self, text: str, at: int, why: str) -> None:
        super().__init__(f"{why} at {at} in {text!r}")
        self.text, self.at = text, at


def parse(text: str) -> Condition:
    """Raises BadCondition."""
    reader = _Reader(text)
    node = reader.one() if len(reader.tokens) == 1 else reader.either()  # most conditions are one name
    if reader.next < len(reader.tokens):
        raise BadCondition(text, reader.tokens[reader.next][0], "left over")
    return node


def _tokens(text: str) -> list[_Token]:
    out: list[_Token] = []
    at, end = 0, len(text.rstrip())
    while at < end:
        found = _TOKEN.match(text, at)
        if found is None:
            raise BadCondition(text, end - len(text[at:end].lstrip()), "can't read")
        token = found[0].lstrip()
        start = found.end() - len(token)
        made = found["sym"] or _ATOMS.get(token)
        if made is None:
            made = _ATOMS[token] = _atom(found, text, start)
        out.append((start, made))
        at = found.end()
    return out


def _atom(found: re.Match[str], text: str, at: int) -> Atom:
    kind, colon, name = found["atom"].rpartition(":")
    if colon and kind not in _PREFIXED:
        raise BadCondition(text, at, f"{kind!r} is no kind of thing")
    fact, op, val = _PREFIXED.get(kind, Fact.STATE), _OPS[found["op"] or ""], found["val"]
    if op in _ORDERINGS:
        if fact is Fact.SENT or not (val.isascii() and val.isdigit()):
            raise BadCondition(text, at, f"{op.value} can't be read here")
        return Atom(fact, name, op, int(val))
    if fact in _NUMBERS:
        raise BadCondition(text, at, f"{kind} needs a number")
    return Atom(fact, name, op, val)


class _Reader:
    def __init__(self, text: str) -> None:
        self.text, self.tokens, self.next = text, _tokens(text), 0

    def either(self) -> Condition:
        return self._joined("|", self._both)

    def _both(self) -> Condition:
        return self._joined("&", self.one)

    def _joined(self, sign: str, inner: Callable[[], Condition]) -> Condition:
        parts = [inner()]
        while self._takes(sign):
            parts.append(inner())
        return parts[0] if len(parts) == 1 else Join(sign == "&", tuple(parts))

    def _takes(self, sign: str) -> bool:
        if self.next < len(self.tokens) and self.tokens[self.next][1] == sign:
            self.next += 1
            return True
        return False

    def one(self) -> Condition:
        if self.next == len(self.tokens):
            raise BadCondition(self.text, len(self.text), "ends too soon")
        at, head = self.tokens[self.next]
        self.next += 1
        if isinstance(head, Atom):
            return ALWAYS if head == Atom(Fact.STATE, "always") else head
        if head == "!":
            return Not(self.one())
        if head == "(":
            node = self.either()
            if self._takes(")"):
                return node
        raise BadCondition(self.text, at, "brackets or signs don't match")
