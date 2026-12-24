"""EN29, EN30, EN32 and EN33: what can be picked, what an answer costs, gives and sets, and changing it."""
from fractions import Fraction

from ashfall_app.design.cards import AddTo
from ashfall_app.design.conditions import ALWAYS, Case, Not
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import Move
from ashfall_app.engine.core.ids import AnswerId, LineKey, OfferId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import GiveAnswer, Refusal, Why
from ashfall_app.game.answers import Given, give as give_in_game
from ashfall_app.game.api import look as looked_at
from ashfall_app.game.page import Look
from ashfall_app.game.visits import settled
from ashfall_app.story import questions
from ashfall_app.story.state import Reply
from tests.story.questions.asking import costs, give, gone_past, is_, left, on_screen, picks, question, reading, reply, see, state_of
from tests.story.small import World, beat, catalogue, flag, held, line, look, new, seen, sets, with_states

Q = OfferId("q")
FULL = (LineKey("full"), LineKey("sorry"))


def always(store: str, amount: int) -> tuple[Case[tuple[questions.Effect, ...]], ...]:
    return (Case(ALWAYS, costs(store, amount)),)


def test_en29_yes_no_and_left_are_kept_apart() -> None:
    book = catalogue(questions=(question("a"), question("b"), question("c", gone_past=left())))
    save = see(look(new(book), book).save)
    save, _ = give(save, book, "a", "yes")
    save, _ = give(save, book, "b", "no")
    save = gone_past(save, book).save
    assert [save.story.answered[OfferId(q)].reply for q in "abc"] == [Reply.YES, Reply.NO, Reply.LEFT]
    assert [save.story.answered[OfferId(q)].answer for q in "abc"] == ["yes", "no", None]


def test_en32_grey_with_its_line_or_absent() -> None:
    greys = (Case(flag("full"), FULL[0]), Case(flag("sorry"), FULL[1]))
    book = catalogue(questions=(question("q", answers=(reply("yes", Not(flag("bar")), grey=greys), reply("no"))),))
    save = look(new(book), book).save
    assert picks(save, book, "q") == ["yes", "no"]
    for raised, line_shown in (({"full": True, "sorry": True}, "full"), ({"sorry": True}, "sorry"), ({}, None)):
        barred = with_states(save, bar=True, **raised)
        got = {c.answer.id: c.grey for c in questions.choices(reading(barred, book), book.questions[Q])}
        assert got == ({"yes": line_shown, "no": None} if line_shown else {"no": None})
        assert picks(barred, book, "q") == ["no"]
        refusal = give_in_game(barred, book, GiveAnswer(Q, AnswerId("yes")), World().seam())
        assert refusal == (Refusal(Why.GREYED, LineKey(line_shown)) if line_shown else Refusal(Why.GONE))


def test_en32_one_over_the_store_says_what_is_short() -> None:
    two = (Case(ALWAYS, (*costs("wood", 3), *costs("iron", 2), *costs("wood", 4, "again"))),)
    book = catalogue(questions=(question("q", answers=(reply("yes", cost=two), reply("no"))),))
    save, town = look(new(book), book).save, World(stores={"wood": held(6), "iron": held(2)})
    yes = GiveAnswer(Q, AnswerId("yes"))
    assert give_in_game(save, book, yes, town.seam()) == Refusal(Why.SHORT, short=((StoreId("wood"), ONE),))
    assert (town.applied, on_screen(save)) == ([], ["q"])
    town.stores["wood"] = held(7)
    got = give_in_game(save, book, yes, town.seam())
    assert isinstance(got, Given)
    assert (town.store(StoreId("wood")).stock, town.store(StoreId("iron")).stock, on_screen(got.save)) == (0, 0, [])


def test_en33_the_first_case_that_holds_is_paid_once_and_read_before_the_answer_sets_anything() -> None:
    cases = (Case(flag("dear"), costs("wood", 5)), Case(flag("cheap"), costs("wood", 1)), Case(ALWAYS, costs("wood", 3)))
    book = catalogue(questions=(question("q", answers=(reply("yes", does=sets(dear=True), cost=cases),)),))
    save = look(new(book), book).save
    for states, paid in (({}, "wood3"), ({"cheap": True}, "wood1"), ({"cheap": True, "dear": True}, "wood5")):
        _, told = give(with_states(save, **states), book, "q", "yes")
        assert [a.id for a in told.asks if isinstance(a, questions.Effect)] == [paid]
    town = World(stores={"wood": held(10)})
    got = give_in_game(save, book, GiveAnswer(Q, AnswerId("yes")), town.seam())
    assert isinstance(got, Given)
    for days in (0, 1, 1):
        look(got.save, book, days, town)
    assert town.store(StoreId("wood")) == held(7)
    assert give_in_game(got.save, book, GiveAnswer(Q, AnswerId("yes")), town.seam()) == Refusal(Why.GONE)


def test_en33_an_answer_gives_things_and_one_left_pays_and_sets_too() -> None:
    bag = Move(ALWAYS, StoreId("meal"), Fraction(4), False)
    book = catalogue(lines=(line("said", "q=yes", sets=sets(heard=True)), line("passed", "p=left")), questions=(
        question("q", answers=(reply("yes", does=sets(way="in"), gives=(bag, Move(flag("never"), StoreId("meal"), Fraction(9), False))),)),
        question("p", gone_past=left(does=sets(gone="off"), cost=always("wood", 3)))))
    save, town = see(look(new(book), book).save), World(stores={"wood": held(2)})
    got = give_in_game(save, book, GiveAnswer(Q, AnswerId("yes")), town.seam())
    assert isinstance(got, Given)
    assert ([x.line for x in got.lines], state_of(got.save, "way"), state_of(got.save, "heard")) == (["said"], "in", True)
    assert town.store(StoreId("meal")) == held(4)
    later = gone_past(got.save, book, world=town)
    assert ([x.line for x in later.lines], state_of(later.save, "gone")) == (["passed"], "off")
    assert town.store(StoreId("wood")) == held(0), "it takes what is there (section 13, 14)"


def test_en30_there_and_back_each_at_its_own_cost() -> None:
    first = (reply("hers", does=sets(bank="hers"), cost=always("wood", 1)), reply("his", does=sets(bank="his")))
    changes = (reply("hers", is_("bank", "his"), sets(bank="hers"), always("wood", 2)),
               reply("his", is_("bank", "hers"), sets(bank="his"), always("wood", 3), refuses=True))
    book = catalogue(lines=(line("moved", "q>his"),),
                     questions=(question("q", answers=first, changes=changes, until=Not(flag("late"))),))
    save, town = look(new(book), book).save, World(stores={"wood": held(20)})
    spoken = list[list[str]]()
    for choice, left_over, reply_now in (("hers", 19, Reply.YES), ("his", 16, Reply.NO), ("hers", 14, Reply.YES), ("his", 11, Reply.NO)):
        got = give_in_game(save, book, GiveAnswer(Q, AnswerId(choice)), town.seam())
        assert isinstance(got, Given)
        save, spoken = got.save, [*spoken, [x.line for x in got.lines]]
        now = save.story.answered[Q]
        assert (state_of(save, "bank"), town.store(StoreId("wood")), now.answer, now.reply) == (choice, held(left_over), choice, reply_now)
    assert (state_of(save, "q"), spoken) == ("hers", [[], ["moved"], [], []]), "its own state is the first answer; remarked on once"
    assert picks(save, book, "q") == ["hers"]
    assert picks(save, book, "q", lambda c: c.stands) == ["his"]
    late = settled(with_states(save, late=True), book, town.seam())
    assert picks(late, book, "q", lambda c: True) == []
    assert give_in_game(late, book, GiveAnswer(Q, AnswerId("hers")), town.seam()) == Refusal(Why.GONE)


def test_en30_what_stands_cannot_be_paid_for_again() -> None:
    both = (reply("sow", does=sets(seed="sow")), reply("eat", does=sets(seed="eat")))
    paid = tuple(reply(a.id, does=a.sets, cost=always("wood", 1)) for a in both)
    book = catalogue(questions=(question("q", answers=both, changes=paid),))
    save, _ = give(look(new(book), book).save, book, "q", "sow")
    assert picks(save, book, "q") == ["eat"]
    refusal = give_in_game(save, book, GiveAnswer(Q, AnswerId("sow")), World(stores={"wood": held(9)}).seam())
    assert refusal == Refusal(Why.NOT_OFFERED)
    assert picks(with_states(save, seed="eat"), book, "q") == ["sow"], "a scene has changed it since"


def test_en30_versions_of_one_change_are_one_choice_the_first_that_holds() -> None:
    first = (reply("open", does=sets(way="open")), reply("shut", does=sets(way="shut")))
    changes = (reply("open", flag("built"), sets(way="open"), always("wood", 2), grey=(Case(ALWAYS, FULL[0]),)),
               reply("open", does=sets(way="open")),
               reply("shut", flag("built"), sets(way="shut"), always("wood", 2)), reply("shut", does=sets(way="shut")))
    book = catalogue(questions=(question("q", answers=first, changes=changes),))
    save, _ = give(look(new(book), book).save, book, "q", "shut")
    for built, wood in ((False, 0), (True, 2)):
        now = with_states(save, built=built)
        found = {c.answer.id: (c.can, sum(int(str(e.amount)) for e in c.cost)) for c in questions.choices(reading(now, book), book.questions[Q])}
        assert picks(now, book, "q", lambda c: True) == ["open", "shut"] and found[AnswerId("open")] == (True, wood)
        assert not found[AnswerId("shut")][0]


def test_en30_another_change_that_comes_to_what_already_is_so_is_not_offered() -> None:
    old, new_way = sets(way="old"), sets(way="new")
    book = catalogue(questions=(question("q", answers=(reply("a", does=old), reply("b", does=old), reply("c", does=new_way)),
                                         changes=(reply("a", does=old), reply("b", does=old), reply("c", does=new_way))),))
    save, _ = give(look(new(book), book).save, book, "q", "a")
    assert (picks(save, book, "q", lambda c: True), picks(save, book, "q")) == (["a", "c"], ["c"])


def test_en30_an_amount_added_is_not_compared_to_tell_what_stands() -> None:
    first = (reply("old", does=sets(way="old")), reply("new", does=sets(way="new")))
    changes = (reply("new", does={**sets(way="new"), StateId("count"): AddTo(1)}), first[0])
    book = catalogue(questions=(question("q", answers=first, changes=changes),))
    save, _ = give(look(new(book), book).save, book, "q", "old")
    assert picks(save, book, "q") == ["new"]
    assert picks(with_states(save, way="new"), book, "q") == ["old"], "a scene has made it so, whatever was added"


def test_the_first_answer_stands_though_a_change_also_sets_that_there_was_one() -> None:
    first = (reply("dry", does=sets(q="dry", bed="dry")), reply("wet", does=sets(q="wet", bed="wet")))
    changes = (reply("dry", is_("bed", "wet"), sets(bed="dry", moved=True)), reply("wet", is_("bed", "dry"), sets(bed="wet", moved=True)))
    book = catalogue(questions=(question("q", answers=first, changes=changes),))
    save, _ = give(look(new(book), book).save, book, "q", "wet")
    assert (picks(save, book, "q"), picks(save, book, "q", lambda c: c.stands)) == (["dry"], ["wet"])
    save, _ = give(save, book, "q", "dry")
    assert (picks(save, book, "q"), picks(save, book, "q", lambda c: c.stands)) == (["wet"], ["dry"])


def test_one_that_was_left_can_be_changed() -> None:
    changes = (reply("full", does=sets(guard="full")), reply("none", does=sets(guard="none")))
    book = catalogue(questions=(question("q", gone_past=left(does=sets(guard="none")), changes=changes),))
    save = gone_past(see(look(new(book), book).save), book).save
    assert (picks(save, book, "q"), picks(save, book, "q", lambda c: c.stands)) == (["full"], ["none"])
    changed, _ = give(save, book, "q", "full")
    now = changed.story.answered[Q]
    assert (now.reply, now.changed, state_of(changed, "q"), state_of(changed, "guard")) == (Reply.YES, True, "left", "full")


def test_the_page_has_each_question_asked_and_each_answer_that_can_change() -> None:
    changes = (reply("no", is_("q", "yes")),)
    book = catalogue(questions=(question("q", changes=changes, until=Not(flag("late"))), question("r", gone_past=left()),
                                question("s", flag("never"))))
    save, _ = give(look(new(book), book).save, book, "q", "yes")
    assert [(s.question.id, s.asked is None) for s in questions.shown(reading(save, book))] == [("q", True), ("r", False)]
    late = with_states(save, late=True)
    assert [s.question.id for s in questions.shown(reading(late, book))] == ["r"]


def test_sc7_a_question_is_held_back_until_the_scenes_before_it_are_read() -> None:
    book = catalogue((beat("a"),), questions=(question("q", seen("a"), gone_past=left()),))
    unread = look(new(book), book, read=False).save
    assert (on_screen(unread), questions.shown(reading(unread, book))) == (["q"], ())
    assert give_in_game(unread, book, GiveAnswer(Q, AnswerId("yes")), World().seam()) == Refusal(Why.GONE)
    assert see(unread).story.asked[Q].seen is None, "it can't be left before it could be seen"


def test_en28_opening_a_question_is_what_shows_its_card() -> None:
    book = catalogue(questions=(question("q", gone_past=left()),))
    save = look(new(book), book).save
    opened = looked_at(save, book, save.economy.time, Look(questions=frozenset({Q})), frozenset())
    assert (on_screen(gone_past(save, book).save), on_screen(gone_past(opened, book).save)) == (["q"], [])
