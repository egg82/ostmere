"""How each `as` says a number, by the sheets' own examples (design/saying/words.py)."""
from fractions import Fraction

import pytest

from ashfall_app.design.saying.words import digits, said, words

EXAMPLES = (
    ("words", "3/2", "one and a half"), ("words", "24", "twenty-four"), ("words", "96", "ninety-six"), ("words", "300", "three hundred"),
    ("words", "125", "one hundred and twenty-five"), ("capital", "12", "Twelve"), ("fraction", "0.13", "an eighth"),
    ("fraction", "0.33", "a third"), ("fraction", "0.52", "half"), ("fraction", "0.66", "two thirds"), ("fraction", "0.3", "three tenths"),
    ("fraction", "0.05", "a twentieth"), ("roughly", "7.7", "nearly eight"), ("roughly", "3.5", "three or four"),
    ("roughly", "1.2", "about one"), ("days", "0.25", "a quarter of a day"), ("days", "0.5", "half a day"), ("days", "1", "a day"),
    ("days", "3.5", "three and a half"), ("times", "1.25", "one and a quarter times"), ("times", "1.9", "nearly twice"),
    ("times", "2", "twice"), ("again", "0.25", "a quarter again"), ("again", "0.5", "half as much again"),
    ("in every", "0.4", "two in every five"), ("in every", "1/3", "one in every three"), ("share", "1", "all"), ("ordinal", "4", "fourth"),
    ("ordinal", "21", "twenty-first"), ("ordinal", "20", "twentieth"), ("noun:load", "0.5", "half a load"), ("noun:night", "2", "two nights"),
    ("noun:cart", "1.5", "one and a half carts"), ("noun:person", "3", "three people"),
    ("over", "1/3", "1/3"), ("over", "0.33", "1/3"), ("over", "2", "2"), ("count:hour", "1", "1 hour"), ("count:hour", "2.5", "2.5 hours"),
    ("noun:hour", "1", "an hour"), ("noun:day", "1", "a day"), ("noun:hide", "1", "a hide"), ("", "0.1", "a tenth"), ("", "2.5", "two and a half"),
)


@pytest.mark.parametrize(("style", "number", "want"), EXAMPLES)
def test_a_number_is_said_as_the_sheets_say_it(style: str, number: str, want: str) -> None:
    assert said(Fraction(number), style, words, "It is ") == want


def test_a_cards_plain_number_is_in_digits() -> None:
    assert [said(Fraction(n), "", digits, "It is ") for n in ("12", "0.75", "100", "1/3")] == ["12", "0.75", "100", "0.33"]
