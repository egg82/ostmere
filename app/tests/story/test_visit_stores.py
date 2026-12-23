"""A visit with the real economy behind it (EN13, EN21, SC7): what a scene gives and takes, and what it then finds counted."""
from collections import Counter
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Facts, Op, Value
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.design.records import Move, StateDef, StateKind
from ashfall_app.design.scenes.moves import come_to
from ashfall_app.economy import changes
from ashfall_app.economy.changes import held
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardState, Economy, Trip
from ashfall_app.economy.steps import Change, Step, apply
from ashfall_app.engine.core.ids import CardId, OfferId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.calendar import Asks
from ashfall_app.game.known import FromEconomy, Seam
from ashfall_app.game.save import Save
from ashfall_app.game.visits import LookedIn, facts_of, visit
from tests.economy import small as town
from tests.economy.towns import holding
from tests.story.small import beat, catalogue, flag, names, new, sets, state, with_states

STONE, WALL = StoreId("stone"), CardId("wall")
ANN, BOB, CAT = PersonId("ann"), PersonId("bob"), PersonId("cat")


def gives(amount: int) -> Move:
    return Move(ALWAYS, STONE, Fraction(amount), False)


def counted(name: str, kind: StateKind = StateKind.FLAG) -> StateDef:
    return replace(state(name, kind), measured=True)


def looks(book: Catalogue, save: Save, seam: Seam | None = None) -> LookedIn:
    return visit(save, book, save.calendar.last_seen + 60, Asks.OPENS, seam or Seam())


def watched(steps: list[Step]) -> Seam:
    """The real economy, and what it answered."""
    def applied(economy: Economy, catalogue: Catalogue, facts: Facts, asked: tuple[Change, ...]) -> Step:
        steps.append(apply(economy, catalogue, facts, asked))
        return steps[-1]
    return Seam(apply=applied)


def with_stone(book: Catalogue, stone: int) -> Save:
    """A store that holds 36."""
    save = new(book)
    return replace(save, economy=holding(save.economy.time, stone=stone))


def test_en21_and_sc7_a_scenes_gift_fills_the_store_then_the_pile_and_says_how_much_went_there() -> None:
    steps = list[Step]()
    book = catalogue((beat("a", moves=(gives(10),)), beat("b", moves=(gives(10),))), cards=(town.card("wall", {"stone": 8}),))
    got = looks(book, with_stone(book, 30), watched(steps))
    assert [(s.moved, s.piled) for s in got.scenes] == [({STONE: units(10)}, {STONE: units(4)}), ({STONE: units(4)}, {STONE: units(4)})]
    assert got.save.story.unshown == got.scenes
    assert [(s.moved, s.piled) for s in steps] == [(s.moved, s.piled) for s in got.scenes]
    assert town.there(got.save.economy, "stone") == 36 and got.save.economy.cards[WALL].pile == {STONE: units(8)}


def test_en21_a_gift_that_fits_the_store_leaves_nothing_in_the_pile() -> None:
    book = catalogue((beat("a", moves=(gives(5),)),), cards=(town.card("wall", {"stone": 8}),))
    got = looks(book, with_stone(book, 30))
    assert [(s.moved, s.piled) for s in got.scenes] == [({STONE: units(5)}, {})]


def test_en13_a_count_that_a_scenes_gift_changes_is_read_again_in_the_same_visit() -> None:
    ash = Move(ALWAYS, StoreId("pale_ash"), Fraction(2), False)
    book = catalogue((beat("a", moves=(ash,)), beat("b", flag("ash_some"), at_once=True)), states=(counted("ash_some"),))
    assert names(looks(book, new(book))) == ["a", "b"]
    none = replace(book, beats={b.id: replace(b, moves=()) for b in book.beats.values()})
    assert names(looks(none, new(none))) == ["a"]


def test_en13_a_count_of_the_storys_own_is_read_again_after_a_scene_that_asks_for_nothing() -> None:
    one = Atom(Fact.STATE, "asked_yes", Op.AT_LEAST, 1)
    book = catalogue((beat("a", sets=sets(q="yes")), beat("b", one, at_once=True)),
                     states=(counted("asked_yes", StateKind.COUNT), state("q", StateKind.CHOICE)))
    book = replace(book, questions={OfferId("q"): town.question("q")})
    assert names(looks(book, new(book))) == ["a", "b"]


def test_en13_a_count_wins_over_what_a_scene_set_and_one_that_nothing_works_out_yet_does_not() -> None:
    book = catalogue((beat("a", sets=sets(ash_some=True, heap=True)), beat("b", flag("ash_some")), beat("c", flag("heap"))),
                     states=(counted("ash_some"), counted("heap")))
    first = looks(book, new(book))
    assert (names(first), names(looks(book, first.save))) == (["a"], ["c"])


def test_what_cards_and_parties_answer_comes_from_the_economy() -> None:
    walk = Trip((ANN, BOB), (CAT,), 0, 9, {})
    cards = {CardId("walk"): CardState(trip=walk), CardId("hut"): CardState(stage=1), CardId("shed"): CardState(stage=2, last_trip=walk)}
    book = catalogue((), cards=(town.card("walk"), replace(town.card("hut"), stages=2), replace(town.card("shed"), stages=2)))
    known = FromEconomy(replace(new(book).economy, cards=cards), book)

    def of(card: str) -> list[object]:
        return [known.value((fact, card)) for fact in (Fact.STAGE, Fact.DONE, Fact.SENT, Fact.PARTY)]
    assert of("walk") == [0, False, {"ann", "bob"}, 2]
    assert of("hut") == [1, False, frozenset(), 0]
    assert of("shed") == [2, True, {"ann", "bob"}, 2]
    assert of("hunt") == [0, False, frozenset(), 0]
    assert [known.busy(p) for p in (ANN, CAT, PersonId("player"))] == ["walk", "walk", None]


def test_what_is_counted_is_kept_only_for_the_very_save_it_was_read_from() -> None:
    """Each change alone, and read again: the economy, the story, the calendar, the catalogue, and what answers for the economy."""
    days = Case[Value](Atom(Fact.STATE, "away", Op.AT_LEAST, 3), "yes")
    book = catalogue(states=(counted("ash_some"), counted("asked_yes", StateKind.COUNT), state("q", StateKind.CHOICE),
                             replace(state("r", StateKind.CHOICE), rule=(days,))))
    book = replace(book, questions={OfferId(q): town.question(q) for q in ("q", "r")})
    save, seam, measured = new(book), Seam(), list[Economy]()

    class Watched(FromEconomy):
        def measured(self, facts: Facts) -> Mapping[StateId, Value]:
            measured.append(self.economy)
            return super().measured(facts)

    def read(save: Save, book: Catalogue, seam: Seam) -> tuple[object, object]:
        facts = facts_of(save, book, seam)
        return facts.value((Fact.STATE, "ash_some")), facts.value((Fact.STATE, "asked_yes"))
    changed = ((replace(save, economy=holding(pale_ash=1)), book, seam, (True, 0)),
               (with_states(save, q="yes"), book, seam, (False, 1)),
               (replace(save, calendar=replace(save.calendar, away=3)), book, seam, (False, 1)),
               (save, book, Seam(lambda _, made: FromEconomy(holding(pale_ash=1), made)), (True, 0)))
    for its_save, its_book, its_seam, answer in changed:
        assert (read(save, book, seam), read(its_save, its_book, its_seam), read(save, book, seam)) == ((False, 0), answer, (False, 0))
    yes = with_states(save, q="yes")
    assert (read(yes, book, seam), read(yes, replace(book, questions={}), seam)) == ((False, 1), (False, 0))
    watched = Seam(Watched)
    assert (read(save, book, watched), read(replace(save, actions=9), book, watched), len(measured)) == ((False, 0), (False, 0), 1)


def test_a_real_save_counts_every_state_that_has_a_row(made: Catalogue) -> None:
    save = new(made)
    facts = facts_of(save, made, Seam())
    assert facts.value((Fact.STATE, "ash_short")) is True and facts.value((Fact.STATE, "asked_yes")) == 0


def test_en21_a_scenes_words_and_its_stores_have_the_same_figures_in_every_scene_that_moves_anything(made: Catalogue) -> None:
    """The story works them out before the economy moves anything."""
    moving, told = [b for b in made.beats.values() if b.moves], 0
    assert len(moving) > 40
    save = replace(new(made), economy=holding(**{m.store: 7 for b in moving for m in b.moves}))
    now = Loop(save.economy, made, facts_of(save, made, Seam())).now().town
    for b in moving:
        said = come_to(b.moves, lambda store: held(now, store), lambda name: int(str(now.facts.value((Fact.STATE, name)) or 0)))
        after, went = now.economy, Counter[StoreId]()
        for move in b.moves:
            after, more = changes.move(replace(now, economy=after), move)
            went.update(more)
        assert said == dict(went), b.id
        told += any(said.values())
    assert told > 30
