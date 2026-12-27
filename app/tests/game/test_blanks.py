"""EN73 and EN74: a line says the run's own number."""
from dataclasses import replace
from fractions import Fraction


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
