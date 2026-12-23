"""What a sum comes to in a run. What a name stands for is asked of `Numbers`; what a condition can read is read here."""
from collections.abc import Callable
from fractions import Fraction
from math import ceil, floor

from ..conditions import Fact, Name, Value
from ..facts import KeptFacts
from ..sum_language import Assume, Calc, Call, Count, Minus, Node, Num, Ref, Say

type Answer = Fraction | str
"""A number, or for a few names the words themselves."""
type Numbers = Callable[[KeptFacts], Callable[[Ref], Answer]]
"""What each reference stands for while those facts hold."""


class NoNumber(LookupError):
    """The run has no number for it: nothing works the name out yet, or it asks about something that never happened."""


class NeverOut(NoNumber):
    """A store that isn't going down has no days left to count: a fill's `never` is said instead."""


def no_numbers(facts: KeptFacts) -> Callable[[Ref], Answer]:
    def ask(ref: Ref) -> Answer:
        raise NoNumber(ref.text)
    return ask


READ = {"days": Fact.DAYS, "visited": Fact.VISITED, "stage": Fact.STAGE}
CALLS: dict[str, Callable[[list[Fraction]], Fraction]] = {
    "min": min, "max": max, "abs": lambda n: abs(n[0]), "up": lambda n: Fraction(ceil(n[0])), "down": lambda n: Fraction(floor(n[0])),
    "round": lambda n: Fraction(floor(n[0] + Fraction(1, 2)))}


def comes_to(node: Node, facts: KeptFacts, numbers: Numbers, word: Callable[[str, Value], Answer]) -> Answer:
    """`word` is what a state's value is called, or its number. Raises NoNumber."""
    asked = numbers(facts)

    def number(part: Node) -> Fraction:
        got = work(part)
        if isinstance(got, str):
            raise NoNumber(f"{got!r} is a word inside a sum")
        return got

    def work(part: Node) -> Answer:
        match part:
            case Num():
                return Fraction(part.text)
            case Count():
                return _count(facts, (Fact.STATE, part.state))
            case Say():
                value = facts.value((Fact.STATE, part.state))
                if value is None or isinstance(value, frozenset):
                    raise NoNumber(part.state)
                return word(part.state, value)
            case Minus():
                return -number(part.part)
            case Call():
                return CALLS[part.name]([number(arg) for arg in part.args])
            case Calc():
                return _calc(part.op, number(part.left), number(part.right))
            case Ref():
                if part.kind == "away":
                    return _count(facts, (Fact.STATE, "away"))
                if part.kind in READ:
                    return _count(facts, (READ[part.kind], part.parts[0]))
                return numbers(facts.supposing(supposed(part)))(part) if part.assume else asked(part)
    return work(node)


def _count(facts: KeptFacts, name: Name) -> Fraction:
    value = facts.value(name)
    if value is None and name[0] is Fact.STATE and name[1] != "away":
        return Fraction(0)
    if not isinstance(value, int) or isinstance(value, bool):
        raise NoNumber(f"{name[0].value}:{name[1]}")
    return Fraction(value)


def _calc(op: str, left: Fraction, right: Fraction) -> Fraction:
    if op == "/":
        if not right:
            raise NoNumber("a part of nothing")
        return left / right
    return left + right if op == "+" else left - right if op == "-" else left * right


def supposed(ref: Ref) -> dict[Name, Value | frozenset[str]]:
    """What each `@` takes as true (format.md, "Sums")."""
    return dict(_one(ref.parts[0], assume) for assume in ref.assume)


def _one(card: str, assume: Assume) -> tuple[Name, Value | frozenset[str]]:
    if assume.name is None:
        return (Fact.PARTY, card), assume.value
    if assume.name == "stage":
        return (Fact.STAGE, card), assume.value
    if assume.name == "sent":
        return (Fact.SENT, card), frozenset({str(assume.value)})
    return (Fact.STATE, assume.name), assume.value
