"""EN73 and EN74: a line says the run's own number."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue, Sum
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import On, Per
from ashfall_app.design.ids import SumId
from ashfall_app.design.records import Blank, Slot
from ashfall_app.design.sum_language import Node, Num, Ref, Calc
from ashfall_app.game.blanks import OWED, spoken
from ashfall_app.game.known import Seam
from ashfall_app.story.lines import UNKNOWN
from tests.economy.small import rate
from tests.game.joined import WALL, book, start
from tests.story import small as story
from tests.story.questions.asking import question, reply
from tests.story.small import flag

COST = "price/a/cost/0"
STILL_OWED = next(name for names in OWED.values() for name in names if name.startswith("game:"))


def ref(text: str) -> Ref:
    kind, _, name = text.partition(":")
    return Ref(kind, tuple(name.split("/" if kind == "rate" else ".")), text)


def says(body: Node, made: Catalogue, style: str = "", where: Slot | str = "talk", never: str = "", text_: str = "It is {n}.",
         **stores: int) -> str:
    made = replace(made, sums={SumId("it"): Sum(SumId("it"), body)})
    line = replace(story.line("l", where), text=text_, blanks={"n": Blank((Case(ALWAYS, SumId("it")),), style, never=never)})
    return spoken(start(made, **stores), made, line, Seam())


def test_en73_a_blank_is_the_runs_own_number() -> None:
    assert [says(ref("store:ore"), book(), ore=n) for n in (3, 40)] == ["It is three.", "It is forty."]
    assert says(ref("people:eating"), book()) != UNKNOWN


def test_en73_a_name_that_nothing_works_out_yet_is_a_mark_and_no_number() -> None:
    assert says(ref(STILL_OWED), book()) == f"It is {UNKNOWN}."
    assert says(Calc("/", Num("4"), ref("store:ore")), book()) == f"It is {UNKNOWN}."


def test_r456_a_store_that_is_not_going_down_is_said_in_the_fills_own_words() -> None:
    def said(text: str, never: str) -> str:
        return says(ref("lasts:ore"), book(), never=never, text_=text, ore=3)
    assert said("It is {n}.", "not soon") == "It is not soon."
    assert said("{n}, they say.", "not soon") == "Not soon, they say."
    assert said("It is {n}.", "") == f"It is {UNKNOWN}."


def test_r456_never_is_not_for_a_number_that_nothing_works_out() -> None:
    assert says(ref(STILL_OWED), book(), never="not soon") == f"It is {UNKNOWN}."


def test_en74_a_changed_cost_changes_the_line_even_before_its_when_holds() -> None:
    def priced(ore: int) -> str:
        cost = rate(COST, On.STORE, "ore", ore, Per.ONCE)
        asked = question("price", answers=(reply("a", when=flag("never"), cost=(Case(ALWAYS, (cost,)),)),))
        return says(ref("cost:price.a.ore"), book(questions=(asked,)))
    assert [priced(n) for n in (3, 5)] == ["It is three.", "It is five."]


def test_en74_a_stages_price_is_what_the_card_asks_and_a_card_shows_digits() -> None:
    def priced(ore: int, where: str) -> str:
        dear = replace(WALL, when=flag("never"), inputs=(Case(ALWAYS, {k: Fraction(ore) for k in WALL.inputs[0].value}),))
        made = book()
        return says(ref("input:wall.ore"), replace(made, cards={**made.cards, WALL.id: dear}), where=where)
    assert [priced(2, "talk"), priced(7, "talk"), priced(7, "card:wall")] == ["It is two.", "It is seven.", "It is 7."]


def reads(text: str, n: str, where: Slot | str = "talk", who: str = "telling", style: str = "", zero: str = "") -> str:
    made = replace(book(), sums={SumId("it"): Sum(SumId("it"), Num(n))})
    line = replace(story.line("l", where, who=who), text=text, blanks={"n": Blank((Case(ALWAYS, SumId("it")),), style, zero)})
    return spoken(start(made), made, line, Seam())


def test_a_plain_number_is_in_digits_only_where_the_games_voice_says_it_on_a_card_a_goal_or_a_screen() -> None:
    said = [reads("It is {n}.", "14", where, who) for where, who in (
        ("card:wall", "telling"), ("card:o_way=left", "telling"), ("card:wall", "martin"), (Slot.SCREEN, "telling"), (Slot.GOAL, "telling"), (Slot.SCREEN, "martin"), (Slot.CHATTER, "telling"),
        (Slot.JOURNAL, "telling"), (Slot.RETURN, "telling"), ("talk", "telling"))]
    assert said == ["It is 14.", "It is 14.", "It is fourteen.", "It is 14.", "It is 14.", *["It is fourteen."] * 5]
    assert reads("It is {n}.", "14", "card:wall", style="words") == "It is fourteen."


@pytest.mark.parametrize("text", ["{n} left.", "Wait. {n} left.", "Why? {n} left.", "\u201c{n} left.\u201d"])
def test_a_number_that_starts_a_sentence_is_a_word_with_a_capital_even_on_a_card(text: str) -> None:
    assert reads(text, "14", "card:wall") == text.replace("{n}", "Fourteen")


def test_a_number_after_a_comma_starts_no_sentence() -> None:
    assert reads("Wait, {n} left.", "14", "card:wall") == "Wait, 14 left."


def test_zero_in_words_is_no_unless_the_fill_says_none() -> None:
    assert [reads(text, "0") for text in ("We have {n} meals.", "There are {n}.", "{n} meals.")] == ["We have no meals.", "There are no.", "No meals."]
    assert [reads(text, "0", zero="none") for text in ("There are {n}.", "We want {n} of them.", "{n} of them.")] == [
        "There are none.", "We want none of them.", "None of them."]
    assert reads("There are {n}.", "3", zero="none") == "There are three."
    assert reads("Meals: {n}.", "0", "card:wall", zero="none") == "Meals: 0."
