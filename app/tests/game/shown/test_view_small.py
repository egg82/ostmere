"""What `game.api.view` promises (the docstrings of game/screen.py and what it is made of), each on one small save."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, BeatId, OutcomeId, PersonId, PlaceId, StateId
from ashfall_app.design.records import Answer, HomePart, Question, Screen, Slot
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.actions import Why
from ashfall_app.game.api import view
from ashfall_app.game.page import Ended, LastVisit, Look, Note
from ashfall_app.game.save import Save
from ashfall_app.game.work import CardChange, Named
from ashfall_app.story.state import Asked, Finish, Result, Said, Scene, Since
from tests.story import small

WOOD, OIL, SHED, ASH = StoreId("wood"), StoreId("oil"), CardId("shed"), OfferId("o_ash")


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
    words = (*(word("item", s) for s in ("wood", "oil")), word("outcome", "won"), word("person", "player"), word("season", "still"),
             Screen("pages", "town", ALWAYS, {"name": "the town"}))
    return replace(made, screens=(*people, *words), stores=frozenset({WOOD, OIL}),
                   people={PersonId(p): (Case(ALWAYS, True),) for p in ("player", "ann", "bob")})


def begun(made: Catalogue, unread: bool = False) -> Save:
    save = small.new(made)
    wood = {WOOD: Segment(0, 100, 0)}
    story = save.story
    if unread:
        scene = Scene(BeatId("B1"), (Said(LineKey("scene_line"), "Hello.", 0),), {WOOD: 40}, piled={WOOD: 10})
        story = replace(story, unshown=(scene,), states={**story.states, StateId("met"): True}, seen={BeatId("B1"): Since(0, 1)},
                        asked={ASH: Asked(Since(0, 1))})
    return replace(save, economy=replace(save.economy, stores=wood), story=story)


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


def test_a_store_that_nobody_has_counted_has_no_amount():
    made = book()
    save = begun(made)
    empty = view(replace(save, economy=replace(save.economy, stores={})), made)
    assert [(s.store, s.now) for s in empty.stores] == [(WOOD, None)], "the shed's card names it, and nothing names the oil"
    assert [(s.store, s.new) for s in view(replace(save, page=replace(save.page, looked=Look(stores=frozenset({WOOD})))), made).stores] == [
        (WOOD, False)]


def test_an_answer_is_offered_greyed_with_its_line_or_not_there():
    made = book()
    save = begun(made)
    got = view(replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))})), made)
    [question] = got.questions
    assert [(a.answer, a.refusal and (a.refusal.why, a.refusal.line)) for a in question.answers] == [
        ("yes", None), ("no", (Why.GREYED, "why_no"))]
    assert got.words == {"why_no": "why_no"} and question.told == "told" and question.answers[0].lines[0] == "btn_yes"


def test_the_party_board_opens_with_the_last_sent_who_can_still_go():
    made = book()
    save = begun(made)
    trip = Trip((PersonId("ann"), PersonId("bob")), (), 0, 0, {})
    out = Trip((PersonId("bob"),), (), 0, 90, {})
    cards = {CardId("walk"): CardState(last_trip=trip), SHED: CardState(trip=out, ends=90, work=Segment(0, 0, 0))}
    walk = next(c for c in view(replace(save, economy=replace(save.economy, cards=cards)), made).cards if c.card == "walk")
    assert walk.usual == ("ann",)
    fresh = next(c for c in view(save, made).cards if c.card == "walk")
    assert fresh.usual == ("bob",) and fresh.changes == (CardChange.FIRST_SHOWN,)


def test_the_last_visits_words_are_there_with_their_part_and_speaker():
    made = book()
    save = begun(made)
    result = Result(Finish(CardId("walk"), 1, OutcomeId("won"), 5), (Said(LineKey("res"), "Won.", 0),))
    last = LastVisit((Said(LineKey("home_open"), "Back.", 0), Said(LineKey("home_wait"), "Waits.", 0)), (Ended(result, ()),),
                     (Said(LineKey("chat"), "Hm.", 0),))
    notes = (Note(Said(LineKey("note"), "See.", 0)), Note(Said(LineKey("note"), "Old.", 0), True))
    got = view(replace(save, page=replace(save.page, last=last, notes=notes)), made)
    assert [(h.text, h.home_part) for h in got.home] == [("Back.", HomePart.OPENER), ("Waits.", HomePart.WAITING)]
    assert [(t.text, t.person) for t in got.talk] == [("Hm.", "bob")] and [n.text for n in got.notes] == ["See."]
    assert [(e.card, e.outcome, [x.text for x in e.lines]) for e in got.ended] == [("walk", "won", ["Won."])]


def test_every_id_in_the_view_is_named_and_no_other():
    made = book()
    got = view(begun(made), made)
    assert got.names[Named.CARD, "shed"] == "name_shed" and got.names[Named.STORE, "wood"] == "the wood"
    assert {i for k, i in got.names if k is Named.CARD} == {c.card for c in got.cards} >= {"shed", "walk"} and (Named.STORE, "oil") not in got.names
    assert (Named.PERSON, PLAYER) not in got.names, "nothing in this view names the player"


def test_a_missing_word_is_none_and_the_wire_takes_it():
    made = book()
    made = replace(made, lines={k: v for k, v in made.lines.items() if k != Slot.GOAL},
                   screens=tuple(s for s in made.screens if s.id != "season:still"))
    got = view(begun(made, unread=True), made)
    assert (got.goal, got.season.name, got.picture, got.scene and got.scene.picture) == (None, None, None, None)
    wire = wire_view(got)
    assert (wire.goal, wire.season.name, wire.picture, wire.scene and wire.scene.picture) == (None, None, None, None)
    cards = wire_view(view(begun(made), made)).cards
    assert cards and all(c.at_place is None for c in cards), "no page of their place has opened"
