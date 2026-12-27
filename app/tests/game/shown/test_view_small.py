"""What `game.api.view` promises (the docstrings of game/screen.py and what it is made of), each on one small save."""
from dataclasses import replace
from fractions import Fraction


from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import Do, Effect, Flow, On, Per
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, PersonId, PlaceId, StateId
from ashfall_app.design.records import Answer, Question, Screen, Slot
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import view
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save
from ashfall_app.game.work import Matters, Named
from ashfall_app.story.state import Asked, Said, Scene, Since
from tests.game.shown.leaks import leaks
from tests.story import small

WOOD, OIL, SHED, ASH = StoreId("wood"), StoreId("oil"), CardId("shed"), OfferId("o_ash")


SEASON_CARD = Screen("screen", "season_card", ALWAYS, {})


def word(kind: str, name: str) -> Screen:
    return Screen("ui-words", f"{kind}:{name}", ALWAYS, {"kind": kind, "text": f"the {name}"})


def asked(name: str) -> Question:
    answers = (Answer(AnswerId("yes"), (LineKey("btn_yes"),), ALWAYS, (), (), (), {}),
               Answer(AnswerId("no"), (LineKey("btn_no"),), small.flag("met"), (Case(ALWAYS, LineKey("why_no")),), (), (), {}),
               Answer(AnswerId("hid"), (LineKey("btn_hid"),), small.flag("met"), (), (), (), {}))
    return Question(OfferId(name), small.ONE_ID, ALWAYS, (PersonId("ann"),), PlaceId("p"), LineKey("told"), answers, None, None, (), ALWAYS, None)


def book() -> Catalogue:
    """A scene that sets `met`, on which a card, a goal line and a name wait."""
    shed = replace(small.card("shed"), inputs=(Case(ALWAYS, {WOOD: Fraction(5)}),))
    walk = replace(small.card("walk"), doer=ByParty((Case(ALWAYS, 2),), 1, (PersonId("ann"), PersonId("bob")), (PersonId("bob"),), ALWAYS, ()))
    late = replace(small.card("late"), when=small.flag("met"))
    lines = (
        small.line("scene_line", "B1", who="ann"), small.line("goal_new", Slot.GOAL, when=small.flag("met")), small.line("goal_old", Slot.GOAL),
        *(small.line(f"name_{c}", f"card:{c}") for c in ("shed", "walk", "late", "hunt")), small.line("shed_text", "card:shed", 2),
        *(small.line(n, "card:o_ash", i) for i, n in enumerate(("ask", "told", "btn_yes", "btn_no", "btn_hid", "why_no"), 1)),
        small.line("home_open", Slot.RETURN, 1), small.line("home_wait", Slot.RETURN, 3), small.line("chat", Slot.CHATTER, who="bob"),
        small.line("note", Slot.SCREEN), small.line("res", "walk=won"))
    made = small.catalogue(beats=(replace(small.beat("B1"), sets=small.sets(met=True)),), lines=lines, cards=(shed, walk, late),
                           states=(small.state("met"),), questions=(asked("o_ash"),))
    people = (Screen("people", "ann", small.flag("met"), {"name": "Ann the smith"}), Screen("people", "ann", ALWAYS, {"name": "a stranger"}))
    words = (*(word("item", s) for s in ("wood", "oil")), word("outcome", "won"), word("person", "player"), word("season", "still"), word("state", "rate_rest"), SEASON_CARD,
             Screen("pages", "town", ALWAYS, {"name": "the town"}))
    return replace(made, screens=(*people, *words), stores=frozenset({WOOD, OIL}),
                   people={PersonId(p): (Case(ALWAYS, True),) for p in ("player", "ann", "bob")})


def begun(made: Catalogue, unread: bool = False) -> Save:
    save = small.new(made)
    wood = {WOOD: Segment(0, 100, 0)}
    story = save.story
    if unread:
        scene = Scene(BeatId("B1"), (Said(LineKey("scene_line"), "Hello.", 0),), {WOOD: 40}, piled={WOOD: 10},
                      unset=frozenset({StateId("met")}))
        story = replace(story, unshown=(scene,), states={**story.states, StateId("met"): True}, seen={BeatId("B1"): Since(0, 1)},
                        asked={ASH: Asked(Since(0, 1))})
    return replace(save, economy=replace(save.economy, stores=wood), story=story)


def test_a_card_is_short_only_of_what_its_pile_and_the_store_dont_have():
    """SC23, EN35, SC47: a pile fills only from a store that is full, so what the store holds counts too. Nobody has counted the oil."""
    made = book()
    shed = replace(made.cards[SHED], inputs=(Case(ALWAYS, {WOOD: Fraction(18), OIL: Fraction(5)}),))
    made = replace(made, cards={**made.cards, SHED: shed})
    save = begun(made)
    save = replace(save, economy=replace(save.economy, stores={WOOD: Segment(0, units(12), 0)}, cards={SHED: CardState(pile={WOOD: units(6)})}))
    got = view(save, made)
    [card] = [c for c in got.cards if c.card == SHED]
    assert (card.matters, card.inputs) == (Matters.SHORT, ((WOOD, units(18), units(18)), (OIL, None, units(5))))
    assert [p.have_units for c in wire_view(got).cards if c.card == SHED for p in c.price] == [units(18), None]


def test_an_unread_scene_holds_back_what_it_changed():
    made = book()
    held, read = view(begun(made, unread=True), made), view(replace(begun(made, True), story=replace(begun(made, True).story, unshown=())), made)
    assert (held.goal, read.goal) == ("goal_old", "goal_new")
    assert [s.now and s.now.start_value for v in (held, read) for s in v.stores if s.store == WOOD] == [70, 100]
    assert ([q.question for q in held.questions], [q.question for q in read.questions]) == ([], [ASH])
    assert "late" not in {c.card for c in held.cards} and "late" in {c.card for c in read.cards}
    assert held.scene is not None and [x.text for x in held.scene.lines] == ["Hello."] and held.scene.moved == ((WOOD, 40),)
    assert held.scene.lines[0].name == "a stranger" and read.scene is None
    assert read.names[Named.PERSON, "ann"] == "Ann the smith"


def test_a_goal_waits_for_the_question_that_its_words_give_away():
    made = book()
    goals = (small.line("goal_asked", Slot.GOAL, when=Atom(Fact.OPEN, ASH)), small.line("goal_old", Slot.GOAL))
    made = replace(made, lines={**made.lines, Slot.GOAL: goals})
    held = begun(made, unread=True)
    read, looked = (replace(held, story=replace(held.story, **more)) for more in (dict(unshown=()), dict(asked={ASH: Asked(Since(0, 1), seen=Since(0, 1))})))
    assert [view(s, made).goal for s in (held, read, looked)] == ["goal_old", "goal_asked", "goal_asked"]
    assert not leaks(view(held, made), held, made)
    assert leaks(replace(view(held, made), goal="goal_asked"), held, made) == ["text at view.goal"]


def test_a_store_that_nobody_has_counted_has_no_amount():
    made = book()
    save = begun(made)
    empty = view(replace(save, economy=replace(save.economy, stores={})), made)
    assert [(s.store, s.now) for s in empty.stores] == [(WOOD, None)], "the shed's card names it, and nothing names the oil"
    assert [(s.store, s.new) for s in view(replace(save, page=replace(save.page, looked=Look(stores=frozenset({WOOD})))), made).stores] == [
        (WOOD, False)]


def test_an_answer_says_the_hours_that_giving_it_would_leave_owed():
    dig = Effect(EffectId("o_ash/dig"), On.HOURS, "hand_hours", Do.TAKE, Fraction(3), Per.ONCE, None, (Flow.TOWN,), unit="hand_hours")
    made = book()
    question = made.questions[ASH]
    yes, *rest = question.answers
    made = replace(made, questions={ASH: replace(question, answers=(replace(yes, cost=(Case(ALWAYS, (dig,)),)), *rest))})
    save = begun(made)
    got = view(replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))})), made)
    assert [(a.answer, a.hours) for a in got.questions[0].answers] == [("yes", 3 * 3600), ("no", 0)]


def test_every_id_in_the_view_is_named_and_no_other():
    made = book()
    got = view(begun(made), made)
    assert got.names[Named.CARD, "shed"] == "name_shed" and got.names[Named.STORE, "wood"] == "the wood"
    assert {i for k, i in got.names if k is Named.CARD} == {c.card for c in got.cards} >= {"shed", "walk"} and (Named.STORE, "oil") not in got.names
    assert {i for k, i in got.names if k is Named.PERSON} == {PLAYER} | {p for c in got.cards for p in (*c.out, *c.usual)}, "whose day it is"
