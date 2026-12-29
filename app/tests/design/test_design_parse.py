"""The compile step's reading of condition text: every form as a tree, what it says of text that isn't in the language and
where, and that every condition the sheet checker reads is among those the other tests read."""
from pathlib import Path

import pytest
import sheet_bill
import sheet_check

from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Join, Not, Op
from ashfall_app.design.parse import BadCondition, parse
from tests.design.design_sheets import SHEETS, design

A, B, C = (Atom(Fact.STATE, name) for name in "abc")
FORMS: dict[str, Condition] = {
    "always": ALWAYS,
    " always ": ALWAYS,
    "!always": Not(ALWAYS),
    "a": A,
    "a=x": Atom(Fact.STATE, "a", Op.IS, "x"),
    "a != x": Atom(Fact.STATE, "a", Op.IS_NOT, "x"),
    "a=3": Atom(Fact.STATE, "a", Op.IS, "3"),
    "a>=3": Atom(Fact.STATE, "a", Op.AT_LEAST, 3),
    "a<=3": Atom(Fact.STATE, "a", Op.AT_MOST, 3),
    "a>3": Atom(Fact.STATE, "a", Op.OVER, 3),
    "a<3": Atom(Fact.STATE, "a", Op.UNDER, 3),
    "seen:K1": Atom(Fact.SEEN, "K1"),
    "waits:K1": Atom(Fact.WAITS, "K1"),
    "done:c_1": Atom(Fact.DONE, "c_1"),
    "stage:c>=2": Atom(Fact.STAGE, "c", Op.AT_LEAST, 2),
    "open:o_x": Atom(Fact.OPEN, "o_x"),
    "days:K1>=3": Atom(Fact.DAYS, "K1", Op.AT_LEAST, 3),
    "visited:c<7": Atom(Fact.VISITED, "c", Op.UNDER, 7),
    "sent:c": Atom(Fact.SENT, "c"),
    "sent:c=p": Atom(Fact.SENT, "c", Op.IS, "p"),
    "sent:c!=p": Atom(Fact.SENT, "c", Op.IS_NOT, "p"),
    "party:c>=3": Atom(Fact.PARTY, "c", Op.AT_LEAST, 3),
    "!a": Not(A),
    "!!a": Not(Not(A)),
    "a & b & c": Join(True, (A, B, C)),
    "a | b | c": Join(False, (A, B, C)),
    "a | b & c": Join(False, (A, Join(True, (B, C)))),
    "a & b | c": Join(False, (Join(True, (A, B)), C)),
    "(a | b) & c": Join(True, (Join(False, (A, B)), C)),
    "!(a | b)": Not(Join(False, (A, B))),
    "!a & b": Join(True, (Not(A), B)),
    "((a))": A,
}
BAD: dict[str, tuple[str, int]] = {
    "": ("ends too soon", 0),
    "a &": ("ends too soon", 3),
    "!": ("ends too soon", 1),
    "a b": ("left over", 2),
    "a)": ("left over", 1),
    "a ?": ("can't read", 2),
    "a & =x": ("can't read", 4),
    "(a": ("brackets or signs don't match", 0),
    "a & (b | c": ("brackets or signs don't match", 4),
    "& a": ("brackets or signs don't match", 0),
    "a & kind:x": ("'kind' is no kind of thing", 4),
    "state:x": ("'state' is no kind of thing", 0),
    "opened:s": ("'opened' is no kind of thing", 0),
    "a | a>=x": (">= can't be read here", 4),
    "sent:c>=1": (">= can't be read here", 0),
    "a & stage:c": ("stage needs a number", 4),
    "days:K1=x": ("days needs a number", 0),
    "visited:K1": ("visited needs a number", 0),
    "party:c!=2": ("party needs a number", 0),
}


@pytest.mark.parametrize("text", FORMS)
def test_each_form_reads_as_its_tree(text: str):
    assert parse(text) == FORMS[text]


@pytest.mark.parametrize("text", BAD)
def test_bad_text_says_why_and_where(text: str):
    why, at = BAD[text]
    with pytest.raises(BadCondition) as caught:
        parse(text)
    assert (str(caught.value), caught.value.at, caught.value.text) == (f"{why} at {at} in {text!r}", at, text)


def test_every_condition_the_checker_reads_is_collected(monkeypatch: pytest.MonkeyPatch):
    built, read = design(), set[str]()
    wrong = sheet_check.Names.wrong

    def noted(self: sheet_check.Names, text: str):
        read.add(text)
        return wrong(self, text)

    monkeypatch.setattr(sheet_check.Names, "wrong", noted)
    sheet_check.problems(built.sheets)
    sheet_bill.problems(built.sheets, Path(SHEETS))
    missing = read - set(built.conditions)
    assert len(read) > 1000 and not missing, sorted(missing)[:10]
