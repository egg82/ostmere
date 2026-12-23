"""EN154: a state's value as its word, by the first of the six that exists."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue, Sum
from ashfall_app.design.compile.source import Source
from ashfall_app.design.compile.story import Lines
from ashfall_app.design.conditions import ALWAYS, Case, Value
from ashfall_app.design.effect_sheets import by_kind, known
from ashfall_app.design.ids import PersonId, StretchId, SumId
from ashfall_app.design.records import Blank, Screen, Slot
from ashfall_app.design.sum_language import Say
from ashfall_app.design.targets import Targets
from ashfall_app.game.blanks import spoken
from ashfall_app.game.api import new_save
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.story.lines import UNKNOWN, word
from tests.game.joined import FIRST, book, start
from tests.story import small as story


def row(kind: str, key: str, **fields: str) -> Screen:
    return Screen(kind, key, ALWAYS, fields, StretchId(""))


def reads(value: Value, *rows: str, where: Slot | str = "talk") -> str:
    """`bed_way` set to `value`, with the ui-words rows given, each saying its own id. n6 is on the roster, with a name."""
    base = book(states=(story.state("bed_way"),))
    made = replace(base, sums={SumId("it"): Sum(SumId("it"), Say("bed_way"))},
                   people={**base.people, PersonId("n6"): (Case[bool](ALWAYS, True),)},
                   screens=(*(row("ui-words", r, text=r) for r in rows), row("people", "n6", name="Six")))
    line = replace(story.line("l", where), text="It is {n}.", blanks={"n": Blank((Case(ALWAYS, SumId("it")),), "")})
    return spoken(story.with_states(start(made), bed_way=value), made, line, Seam())


ORDER = ("value:bed_way=n6", "value:bed=n6", "value:*=n6")


@pytest.mark.parametrize("first", range(3))
def test_en154_a_ui_words_row_is_taken_in_order_before_a_name(first: int) -> None:
    assert reads("n6", *reversed(ORDER[first:]), "skill:n6") == f"It is {ORDER[first]}."


def test_en154_then_a_persons_name_then_a_skills_word_then_the_number() -> None:
    assert reads("n6", "skill:n6") == "It is Six."
    assert reads("player", "person:player") == "It is person:player."
    assert reads("cooking", "skill:cooking") == "It is skill:cooking."
    assert reads(6) == "It is six."
    assert reads("6") == "It is six.", "a choice state keeps its numbers as text"
    assert reads(6, where="card:wall") == "It is 6."
    assert reads(6, "value:*=6") == "It is value:*=6."
    assert reads("nothing") == f"It is {UNKNOWN}."
    assert reads(True) == f"It is {UNKNOWN}."


def test_en154_every_value_of_every_setting_on_the_sheets_has_words(made: Catalogue) -> None:
    facts = facts_of(new_save(made, 7, FIRST), made, Seam())
    values = {(setting.state, value) for card in made.cards.values() for setting in card.settings for c in setting.values for value in c.value}
    assert values
    for state, value in values:
        word(made, facts, state, value)


def test_a_fills_zero_is_read_from_the_sheet() -> None:
    unread = Source({"stretch": [], "states": []}, Targets((), known(by_kind({}))))
    lines = Lines(unread, {("i-1", "f"): ((Case(ALWAYS, SumId("it")),), "")}, {})
    assert [lines.blank("i-1", fill).zero for fill in ({"from": "f", "zero": "none"}, {"from": "f"})] == ["none", ""]
