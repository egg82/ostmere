"""How a number is said (format.md, "Sums", `as`). The one written rule for rounding, settled against the sheets' examples:

- `fraction` and `share` say the nearest of the parts people have a word for (PARTS), so 0.13 is an eighth and 0.52 a half.
- `roughly` says a whole number bare, up to a third over it "about", from two thirds the next one with "nearly", and between
  those both ("three or four").
- Everything else is exact down to halves, thirds and quarters, and past that the nearest whole number.
"""
import re
from collections.abc import Callable, Sequence
from fractions import Fraction
from math import floor

from .sums import Answer, NoNumber

SMALL = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
         "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
NAMED = {2: "half", 3: "third", 4: "quarter", 5: "fifth", 8: "eighth", 10: "tenth", 12: "twelfth", 20: "twentieth"}
PARTS = sorted({Fraction(n, d) for d in NAMED for n in range(1, d) if n == 1 or d in (3, 4, 5, 10)}, key=lambda p: p.denominator)
PLURALS = {"person": "people", "loaf": "loaves"}
AN = ("a", "e", "i", "o", "u", "hour")
STARTS = re.compile(r"(^|[.!?…])[\s\"'“”‘’(]*$")
HALF, THIRD = Fraction(1, 2), Fraction(1, 3)


def listed(names: Sequence[str]) -> str:
    """Names as a line lists them, one or more."""
    return f"{', '.join(names[:-1])} and {names[-1]}" if len(names) > 1 else names[0]


def whole(n: int) -> str:
    if n < 0:
        return f"minus {whole(-n)}"
    if n < 20:
        return SMALL[n]
    if n < 100:
        return TENS[n // 10] + (f"-{SMALL[n % 10]}" if n % 10 else "")
    size, name = next((s, w) for s, w in ((1_000_000, "million"), (1000, "thousand"), (100, "hundred")) if n >= s)
    left = n % size
    return f"{whole(n // size)} {name}" + (f"{' and' if left < 100 else ''} {whole(left)}" if left else "")


def nearest(n: Fraction) -> int:
    return floor(n + HALF)


def part(n: Fraction) -> str:
    """Of one, between nothing and one."""
    close = min(PARTS, key=lambda p: abs(p - n))
    name = NAMED[close.denominator]
    if close == HALF:
        return name
    if close.numerator == 1:
        return f"{'an' if name[0] == 'e' else 'a'} {name}"
    return f"{whole(close.numerator)} {name}s"


def words(n: Fraction) -> str:
    if n < 0:
        return f"minus {words(-n)}"
    if n.denominator not in (1, 2, 3, 4):
        return part(n) if n < 1 else whole(nearest(n))
    over = n - floor(n)
    if not over:
        return whole(floor(n))
    return part(over) if n < 1 else f"{whole(floor(n))} and {'a half' if over == HALF else part(over)}"


def digits(n: Fraction) -> str:
    return f"{float(n):.2f}".rstrip("0").rstrip(".")


def _roughly(n: Fraction) -> str:
    low, over = floor(n), n - floor(n)
    if not over or n < 1:
        return words(n)
    if over <= THIRD:
        return f"about {whole(low)}"
    return f"nearly {whole(low + 1)}" if over >= 1 - THIRD else f"{whole(low)} or {whole(low + 1)}"


def _times(n: Fraction) -> str:
    if n.denominator not in (1, 2, 3, 4):
        near = nearest(n)
        return f"{'nearly' if near > n else 'about'} {_times(Fraction(near))}"
    return {1: "once", 2: "twice"}.get(floor(n), f"{words(n)} times") if n.denominator == 1 else f"{words(n)} times"


def _again(n: Fraction) -> str:
    return "as much again" if n == 1 else "half as much again" if n == HALF else f"{fraction(n)} again"


def _in_every(n: Fraction) -> str:
    close = n.limit_denominator(10)
    return f"{whole(close.numerator)} in every {whole(close.denominator)}"


def _days(n: Fraction) -> str:
    if n == 1:
        return "a day"
    return words(n) if n > 1 or not n else "half a day" if part(n) == "half" else f"{part(n)} of a day"


def fraction(n: Fraction) -> str:
    return part(n) if 0 < n < 1 else words(n)


def _ordinal(n: Fraction) -> str:
    head, dash, last = whole(nearest(n)).rpartition("-")
    ending = ORDINALS.get(last) or (f"{last[:-1]}ieth" if last.endswith("y") else f"{last}th")
    return f"{head}{dash}{ending}"


def _over(n: Fraction) -> str:
    if n.denominator == 1:
        return digits(n)
    close = min(PARTS, key=lambda p: abs(p - n)) if 0 < n < 1 else n.limit_denominator(12)
    return f"{close.numerator}/{close.denominator}"


def _count(n: Fraction, noun: str) -> str:
    return f"{digits(n)} {noun if n == 1 else PLURALS.get(noun, f'{noun}s')}"


def _noun(n: Fraction, noun: str) -> str:
    one = f"{'an' if noun.startswith(AN) else 'a'} {noun}"
    if n == 1:
        return one
    if n == HALF:
        return f"half {one}"
    return f"{words(n)} {PLURALS.get(noun, f'{noun}s')}"


SAID: dict[str, Callable[[Fraction], str]] = {
    "words": words, "capital": words, "capitals": lambda n: words(n).upper(), "fraction": fraction, "roughly": _roughly, "times": _times, "again": _again,
    "in every": _in_every, "days": _days, "ordinal": _ordinal, "over": _over, "percent": lambda n: f"{digits(n)}%",
    "share": lambda n: "all" if n == 1 else fraction(n), "article": lambda n: "a" if n == 1 else words(n), "exact": digits}


def said(answer: Answer, style: str, plain: Callable[[Fraction], str], left: str, zero: str = "") -> str:
    """`plain` is how one with no `as` is said where the line plays, `left` the line before the blank. At the start of a sentence it is in words
    with a capital wherever it stands. A zero in words is "no", or "none" where `zero` says so because no noun follows. Raises NoNumber for a `noun` that the sheet doesn't name."""
    starts = STARTS.search(left) is not None
    plain = words if starts else plain
    if isinstance(answer, str):
        out = answer
    elif style.startswith("noun"):
        noun = style.partition(":")[2]
        if not noun:
            raise NoNumber("a noun the sheet doesn't name")
        out = _noun(answer, noun)
    elif style.startswith("count:"):
        out = _count(answer, style.partition(":")[2])
    else:
        out = SAID[style](answer) if style else plain(answer)
    if out == "no" and zero == "none":
        out = "none"
    return out[:1].upper() + out[1:] if starts or style == "capital" else out
