"""EN8 and EN23: no worked-out state reads itself and no two scenes wait for each other, in made-up designs and in one
pass over the sheets."""
import pytest

from ashfall_app.design import parse
from ashfall_app.design.circles import circles
from ashfall_app.design.conditions import Case, Cases, Fact, Name, Value
from tests.design.design_sheets import design


def rules(**whens: str) -> dict[str, Cases[Value]]:
    return {state: (Case(parse.parse(when), True),) for state, when in whens.items()}


def state(name: str) -> Name:
    return Fact.STATE, name


def waits(name: str) -> Name:
    return Fact.WAITS, name


@pytest.mark.parametrize(("ruled", "whens", "found"), [
    (rules(a="a"), {}, [(state("a"), state("a"))]),
    (rules(a="!b", b="x | a>=2"), {}, [(state("a"), state("b"), state("a"))]),
    ({}, {"K1": "waits:K2", "K2": "!waits:K1"}, [(waits("K1"), waits("K2"), waits("K1"))]),
    (rules(a="waits:K1"), {"K1": "a"}, [(state("a"), waits("K1"), state("a"))]),
    (rules(a="b & c", b="d", c="d", d="x"), {"K1": "a & waits:K2", "K2": "seen:K1"}, []),
])
def test_each_circle_is_found_and_named(ruled: dict[str, Cases[Value]], whens: dict[str, str],
                                        found: list[tuple[Name, ...]]):
    assert circles(ruled, {beat: parse.parse(when) for beat, when in whens.items()}) == found


def test_the_sheets_have_no_circle():
    built = design()
    assert len(built.rules) > 100 and len(built.whens) > 100
    assert circles(built.rules, built.whens) == []
