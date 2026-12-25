"""What `game.api.view` promises (the docstrings of game/screen.py and what it is made of), each on one small save."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import CardTarget, Cause, Do, Effect, Flow, On, Per
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, OutcomeId, PersonId, PlaceId, StateId
from ashfall_app.design.parts.walkers import Walkers
from ashfall_app.design.records import Answer, HomePart, Question, Screen, Slot
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import RATE_SCALE, units
from ashfall_app.game.actions import Why
from ashfall_app.game.api import look, view
from ashfall_app.game.page import Ended, LastVisit, Look, Note
from ashfall_app.game.save import Save
from ashfall_app.game.show.seen import card_looks
from ashfall_app.game.work import CardChange, Matters, Named
from ashfall_app.story.state import Asked, Finish, Result, Said, Scene, Since
from tests.economy.small import line, rate
from tests.game.shown.acquainted import knows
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


@pytest.mark.parametrize(("then", "now", "work", "marks"), [
    (0, 100, None, (CardChange.NEED_MET,)), (100, 100, None, ()), (0, 0, None, ()), (0, 100, Segment(0, 0, 0), ()),
])
def test_a_card_is_marked_once_what_it_was_short_of_is_there(then: int, now: int, work: Segment | None, marks: tuple[CardChange, ...]):
    """Against the card as it was last looked at (SC22), which the same rule kept. One under way is waiting for nothing."""
    made = book()

    def holding(wood: int) -> Save:
        save = begun(made)
        return replace(save, economy=replace(save.economy, stores={WOOD: Segment(0, units(wood), 0)}))

    save = holding(now)
    save = look(save, made, save.economy.time, Look(cards=card_looks(holding(then), made, (SHED,))), frozenset())
    save = replace(save, economy=replace(save.economy, cards={SHED: CardState(work=work)}))
    assert next(c for c in view(save, made).cards if c.card == SHED).changes == marks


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


def test_a_card_under_way_names_no_price_since_it_was_paid_as_the_work_started():
    made = book()
    save = begun(made)
    for work, wants in ((None, ((WOOD, 0, units(5)),)), (Segment(0, 0, 0), ())):
        at = replace(save, economy=replace(save.economy, stores={WOOD: Segment(0, 0, 0)}, cards={SHED: CardState(work=work)}))
        assert [c.inputs for c in view(at, made).cards if c.card == SHED] == [wants]


@pytest.mark.parametrize(("sent", "wants"), [((), ()), (("ann",), ((WOOD, units(3), units(8)),)), (("ann", "bob"), ((WOOD, units(3), units(16)),))])
def test_a_card_short_of_its_partys_food_names_it(sent: tuple[str, ...], wants: tuple[tuple[StoreId, int, int], ...]):
    """SC23, ruling 338: the food goes with those picked, so with nobody picked there is none to name."""
    made, walk = book(), CardId("walk")
    food = replace(rate("food", On.NEED, "wood", 8, Per.EACH), each=(CardTarget(walk),), walkers=Walkers())
    made = replace(made, effects={food.id: food}, cards={**made.cards, walk: replace(made.cards[walk], hours_out=(Case(ALWAYS, 24),))})
    save = begun(made)
    waiting = CardState(next_party=tuple(PersonId(p) for p in sent))
    save = replace(save, economy=replace(save.economy, stores={WOOD: Segment(0, units(3), 0)}, cards={walk: waiting}))
    [card] = [c for c in view(save, made).cards if c.card == walk]
    assert (card.matters, card.inputs) == (Matters.SHORT if sent else Matters.NOTHING, wants)


def test_a_job_in_the_town_says_when_it_is_done_and_not_when_somebody_is_back():
    """SC23, the time left. Nobody left the town for it, so there is no return to wait for, and none that is past."""
    made = book()
    save = begun(made)
    save = knows(save, ["bob"])
    for back, shown in ((0, None), (90, 90)):
        trip = Trip((PersonId("bob"),), (), 0, back, {})
        walk = CardState(work=Segment(0, 0, 0), ends=120, trip=trip)
        [card] = [c for c in view(replace(save, economy=replace(save.economy, cards={CardId("walk"): walk})), made).cards if c.card == "walk"]
        assert (card.back_at, card.ready_at, card.out) == (shown, 120, trip.people)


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


def test_what_the_named_sources_of_a_store_dont_account_for_is_one_row_under_its_own_name():
    made, saw = book(), line("saw", {"wood": 2})
    made = replace(made, cards={**made.cards, saw.id: saw}, lines={**made.lines, "card:saw": (small.line("name_saw", "card:saw"),)})
    town = replace(made, effects={e.id: e for e in (rate("well", On.STORE, "wood", "1/7"), rate("drip", On.STORE, "wood", "1/7"))})
    for catalogue, hourly, rows in ((made, Fraction(4), ["saw"]), (town, 4 + Fraction(2, 7), ["saw", None])):
        got = view(begun(catalogue), catalogue)
        [store] = [s for s in got.stores if s.store == WOOD]
        assert store.now is not None and store.now.rate == int(hourly * RATE_SCALE)
        assert [source for source, _ in store.sources] == rows
        assert store.sources[0][1] == 4 * RATE_SCALE and sum(by for _, by in store.sources) == store.now.rate
        assert [(r.source, r.name) for s in wire_view(got).stores if s.store == "wood" for r in s.sources] == [
            (source, "the rate_rest" if source is None else "name_saw") for source in rows]


def test_rates_of_one_cause_are_one_row_named_by_the_last_of_its_words_that_holds():
    made = book()
    rows = [(ALWAYS, "the draught"), (ALWAYS, "{ann}'s draught"), (small.flag("never"), "no draught")]
    words = tuple(Screen("ui-words", "cause:draught", when, {"kind": "cause", "text": text}) for when, text in rows)
    rates = [replace(rate(name, On.STORE, "wood", "1/7"), shown_as=Cause("draught")) for name in ("well", "drip")]
    town = replace(made, effects={e.id: e for e in (*rates, rate("leak", On.STORE, "wood", "1/7"))}, screens=(*made.screens, *words))
    got = view(begun(town), town)
    [store] = [s for s in got.stores if s.store == WOOD]
    assert [source for source, _ in store.sources] == ["draught", None]
    assert store.now is not None and sum(by for _, by in store.sources) == store.now.rate
    assert [(r.source, r.name) for s in wire_view(got).stores if s.store == "wood" for r in s.sources] == [
        ("draught", "a stranger's draught"), (None, "the rate_rest")]


def test_what_rounding_alone_would_leave_of_a_stores_rate_is_no_row_of_its_own():
    made, saws = book(), (line("saw", {"wood": "1/7"}), line("axe", {"wood": "1/7"}))
    made = replace(made, cards={**made.cards, **{c.id: c for c in saws}},
                   lines={**made.lines, **{f"card:{c.id}": (small.line(f"name_{c.id}", f"card:{c.id}"),) for c in saws}})
    [store] = [s for s in view(begun(made), made).stores if s.store == WOOD]
    assert store.now is not None and store.now.rate == RATE_SCALE * 2 // 7, "one unit more than the two rounded down come to"
    assert sorted(by for _, by in store.sources) == [RATE_SCALE // 7, RATE_SCALE // 7 + 1]
    assert {source for source, _ in store.sources} == {"saw", "axe"}


def test_a_card_that_takes_a_store_and_makes_it_has_one_row_there():
    made, saw = book(), line("saw", {"wood": 3}, {"wood": "1/2"})
    made = replace(made, cards={**made.cards, saw.id: saw}, lines={**made.lines, "card:saw": (small.line("name_saw", "card:saw"),)})
    got = view(begun(made), made)
    [store] = [s for s in got.stores if s.store == WOOD]
    assert store.now is not None and store.now.rate != 0 and store.sources == (("saw", store.now.rate),)


def test_an_answer_is_offered_greyed_with_its_line_or_not_there():
    made = book()
    save = begun(made)
    got = view(replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))})), made)
    [question] = got.questions
    assert [(a.answer, a.refusal and (a.refusal.why, a.refusal.line)) for a in question.answers] == [
        ("yes", None), ("no", (Why.GREYED, "why_no"))]
    assert got.words == {"why_no": "why_no"} and question.told == "told" and question.answers[0].lines[0] == "btn_yes"


def test_an_answer_says_the_hours_that_giving_it_would_leave_owed():
    dig = Effect(EffectId("o_ash/dig"), On.HOURS, "hand_hours", Do.TAKE, Fraction(3), Per.ONCE, None, (Flow.TOWN,), unit="hand_hours")
    made = book()
    question = made.questions[ASH]
    yes, *rest = question.answers
    made = replace(made, questions={ASH: replace(question, answers=(replace(yes, cost=(Case(ALWAYS, (dig,)),)), *rest))})
    save = begun(made)
    got = view(replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))})), made)
    assert [(a.answer, a.hours) for a in got.questions[0].answers] == [("yes", 3 * 3600), ("no", 0)]


def test_a_questions_words_are_the_version_that_holds_wherever_its_record_names_the_first():
    """An answer's `card`, the question's `told` and `holds` and a grey reason name a line's first version (389)."""
    met = small.flag("met")
    seats = ("ask", "told", "btn", "text", "why", "no_btn", "no_text", "keeps")
    lines = tuple(x for n, seat in enumerate(seats, 1) for x in (small.line(f"{seat}_then", "card:o_ash", n, met), small.line(seat, "card:o_ash", n)))
    first = {seat: LineKey(f"{seat}_then") for seat in seats}
    yes = Answer(AnswerId("yes"), (first["btn"], first["text"]), ALWAYS, (), (), (), {})
    no = Answer(AnswerId("no"), (first["no_btn"], first["no_text"]), small.flag("never"), (Case(ALWAYS, first["why"]),), (), (), {})
    question = Question(ASH, small.ONE_ID, ALWAYS, (PersonId("ann"),), PlaceId("p"), first["told"], (yes, no), None, first["keeps"], (), ALWAYS, None)
    made = book()
    made = replace(made, lines={**made.lines, "card:o_ash": lines}, questions={ASH: question},
                   states={**made.states, **{s.id: s for s in (small.state("never"),)}})
    save = begun(made)
    for holds, end in ((True, "_then"), (False, "")):
        states = {**save.story.states, StateId("met"): holds}
        got = view(replace(save, story=replace(save.story, states=states, asked={ASH: Asked(Since(0, 1))})), made)
        [shown] = got.questions
        assert [a.lines for a in shown.answers] == [(f"btn{end}", f"text{end}"), (f"no_btn{end}", f"no_text{end}")]
        assert (shown.lines, shown.told, shown.holds) == ((f"ask{end}",), f"told{end}", f"keeps{end}")
        assert got.words == {"why_then": f"why{end}"}


def test_an_answer_none_of_whose_button_lines_holds_is_an_error():
    made = book()
    lines = tuple(replace(x, when=small.flag("met")) if x.id == "btn_yes" else x for x in made.lines["card:o_ash"])
    made = replace(made, lines={**made.lines, "card:o_ash": lines})
    save = begun(made)
    with pytest.raises(ValueError, match="btn_yes"):
        view(replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))})), made)


def test_the_party_board_opens_with_the_last_sent_who_can_still_go():
    made = book()
    save = begun(made)
    save = knows(save, ["ann", "bob"])
    trip = Trip((PersonId("ann"), PersonId("bob")), (), 0, 0, {})
    out = Trip((PersonId("bob"),), (), 0, 90, {})
    cards = {CardId("walk"): CardState(last_trip=trip), SHED: CardState(trip=out, ends=90, work=Segment(0, 0, 0))}
    walk = next(c for c in view(replace(save, economy=replace(save.economy, cards=cards)), made).cards if c.card == "walk")
    assert walk.usual == ("ann",)
    fresh = next(c for c in view(save, made).cards if c.card == "walk")
    assert fresh.usual == ("bob",) and fresh.changes == (CardChange.FIRST_SHOWN,)


def test_the_player_has_a_day_before_there_is_any_mix():
    got = view(begun(book()), book())
    assert [(d.who, d.active, d.running) for d in got.days] == [(PLAYER, None, None)] and got.mixes == ()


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
    assert {i for k, i in got.names if k is Named.PERSON} == {PLAYER} | {p for c in got.cards for p in (*c.out, *c.usual)}, "whose day it is"


def test_the_season_is_shown_once_its_card_opens():
    """`season_card` of screen.jsonl. Until it holds the page has no season, as in the opening."""
    made = book()
    met = replace(made, screens=tuple(replace(s, when=small.flag("met")) if s is SEASON_CARD else s for s in made.screens))
    save = begun(met)
    later = replace(save, story=replace(save.story, states={**save.story.states, StateId("met"): True, StateId("season"): "still"}))
    before, after = view(save, met), view(later, met)
    assert (before.season, wire_view(before).season) == (None, None)
    assert after.season and wire_view(after).season
    shown = wire_view(after).season
    assert shown and (shown.season_id, shown.next_id) == ("still", None), "what a rule would wait on"


def test_a_missing_word_is_none_and_the_wire_takes_it():
    made = book()
    made = replace(made, lines={k: v for k, v in made.lines.items() if k != Slot.GOAL},
                   screens=tuple(s for s in made.screens if s.id != "season:still"))
    got = view(begun(made, unread=True), made)
    assert got.season and (got.goal, got.season.name, got.picture, got.scene and got.scene.picture) == (None, None, None, None)
    wire = wire_view(got)
    assert wire.season and (wire.goal, wire.season.name, wire.picture, wire.scene and wire.scene.picture) == (None, None, None, None)
    cards = wire_view(view(begun(made), made)).cards
    assert cards and all(c.at_place is None for c in cards), "no page of their place has opened"


def test_the_journal_has_a_page_a_day_without_the_notes_and_says_which_are_new():
    """SC51, SC53, EN80, ruling 420. What an unread scene may have brought waits until it is read, also when the scene is from the day before."""
    made = book()
    made = replace(made, screens=(*made.screens, word("heading", "journal_pages"), word("heading", "waiting"),
                                  Screen("ui-words", "heading:day_page", ALWAYS, {"kind": "heading", "text": "Leaf {n}"})))
    early, late, note, last = (Said(LineKey(name), f"{name}, 3 cords.", dawn) for name, dawn in (("early", 0), ("late", 0), ("note", 0), ("last", 2)))
    save = begun(made, unread=True)
    scene = replace(save.story.unshown[0], lines=(Said(LineKey("scene_line"), "Hello.", 2),))
    save = replace(save, calendar=replace(save.calendar, days=3), story=replace(save.story, unshown=(scene,), journal=(early, late, last)),
                   page=replace(save.page, notes=(Note(note, dismissed=True),)))

    def pages(s: Save) -> list[tuple[str, list[str], bool]]:
        [journal] = [p for p in view(s, made).book if p.title == "the journal_pages"]
        return [(p.page, [line.line for line in p.lines], p.new) for p in journal.pages]

    first = ("day_0_2", ["early", "late"], True)
    assert pages(save) == [first]
    assert view(save, made).book[0].pages[0].title == "Leaf 2"
    save = look(save, made, save.economy.time, Look(read=frozenset({"day_0_2"})), frozenset())
    after = pages(replace(save, story=replace(save.story, unshown=())))
    assert after == [(*first[:2], False), ("day_2_1", ["last"], True)]
    more = replace(save, story=replace(save.story, unshown=(), journal=(early, late, replace(early, line=LineKey("third")), last)))
    assert [new for _, _, new in pages(more)] == [True, True]
