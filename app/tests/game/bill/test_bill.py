"""EN64: the season's bill, over a whole save. A visit turns the season, the bill is taken, and what it sets reaches the story."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import BillLine, Card, Due, EachSeason
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Not, Op, Value
from ashfall_app.design.effects import CardTarget, Effect, Flow, On, Per, StoreTarget
from ashfall_app.design.ids import BillId, EffectId, StateId
from ashfall_app.design.records import Answer, Left, Question, StateKind
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardState
from ashfall_app.economy.steps import town as town_now
from ashfall_app.economy.stores import cap, put
from ashfall_app.engine.core.ids import AnswerId, CardId, OfferId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, units
from ashfall_app.game.api import Done, act, advance, new_save, visit
from ashfall_app.game.actions import GiveAnswer
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Answered, Reply
from tests.economy.small import DAY, question, rate
from tests.game.joined import FIRST, book, job, with_mix
from tests.story import small as story
from tests.story.small import flag, sets

ALL = frozenset(Due)
NOW = 100


def fee(name: str, n: int, store: str = "hair", **more: Any) -> Effect:
    return rate(name, On.STORE, store, -n, Per.SEASON, **more)


def hours(name: str, n: int) -> Effect:
    return replace(rate(name, On.NEED, "hand_hours", n, Per.SEASON, unit="hand_hours"), reaches=(Flow.TOWN,))


def owed(name: str, price: str = "", order: int = 1, joins: Condition = ALWAYS, **more: Any) -> BillLine:
    line = BillLine(BillId(name), (EffectId(price or name),), joins, None, frozenset({"clear", "still", "drift"}), ALL, order, {}, {}, (), (), (),
                    Due.TURN)
    return replace(line, **more)


def made(lines: tuple[BillLine, ...], effects: tuple[Effect, ...], cards: tuple[Card, ...] = (), states: tuple[str, ...] = (),
         questions: tuple[Question, ...] = (), rules: Mapping[str, Condition] | None = None) -> Catalogue:
    season = replace(story.state("season", StateKind.CHOICE), values=("clear", "still", "drift"))
    flags = [story.state(s) for s in ("go_drift", "go_still", "go_clear", "o_go_on", *states)]
    ruled = [story.state(name, rule=rule) for name, rule in (rules or {}).items()]
    turns = tuple(story.beat(f"to_{s}", when=flag(f"go_{s}"), sets=sets(season=s)) for s in ("drift", "still", "clear"))
    out = book(*cards, beats=(*turns, story.beat("lift_night", when=flag("lift")), story.beat("wake", when=flag("never"))),
               states=(season, story.state("lift"), story.state("never"), *flags, *ruled), questions=questions)
    names = {str(t.store) for e in effects for t in e.reaches if isinstance(t, StoreTarget)}
    return replace(out, bill=lines, effects={**out.effects, **{e.id: e for e in effects}}, stores=out.stores | {StoreId(s) for s in names})


def begun(catalogue: Catalogue, season: str = "clear", states: Mapping[str, Value] | None = None, **stores: int) -> Save:
    save = new_save(catalogue, 7, FIRST)
    held = {StoreId(s): put(units(n), 0) for s, n in sorted({"dry_wood": 30, **stores}.items())}
    return story.with_states(replace(save, economy=replace(save.economy, stores=held)), season=season, **(states or {}))


def turned(save: Save, catalogue: Catalogue, to: str = "drift", at: int = NOW) -> Save:
    return visit(story.with_states(save, **{f"go_{to}": True}), catalogue, at, True).save


def has(save: Save, store: str = "hair") -> Fraction:
    return Fraction(save.economy.stores[StoreId(store)].start_value, QUANTITY_SCALE)


def late(save: Save) -> set[str]:
    return {str(name) for name in save.economy.unpaid}


def stands(save: Save, name: str) -> Value:
    value = facts_of(save, BOOKS[save.made_under], Seam()).value((Fact.STATE, name))
    assert not isinstance(value, frozenset)
    return value


BOOKS: dict[str, Catalogue] = {}


def known(catalogue: Catalogue) -> Catalogue:
    BOOKS[catalogue.digest] = catalogue
    return catalogue


THREE = (owed("a", order=1), owed("b", order=2), owed("c", order=3))
FEES = (fee("a", 6), fee("b", 20), fee("c", 3))


def test_a_line_is_paid_whole_or_passed_over_for_the_next():
    book_ = known(made(THREE, FEES))
    save = turned(begun(book_, hair=10), book_)
    assert has(save) == 1 and late(save) == {"b"}


def test_the_players_order_comes_first():
    book_ = known(made(THREE, FEES))
    save = begun(book_, hair=20)
    save = replace(save, economy=replace(save.economy, orders=replace(save.economy.orders, bill=(BillId("b"),))))
    assert late(turned(save, book_)) == {"a", "c"}


def test_no_season_and_no_join_asks_for_nothing():
    lines = (owed("a", seasons=frozenset({"clear"})), owed("b", joins=flag("never")), owed("c", leaves=ALWAYS))
    book_ = known(made(lines, FEES))
    save = turned(begun(book_, hair=30), book_)
    assert has(save) == 30 and not late(save)


def test_paying_sets_a_state_after_the_turns_own_sets_and_not_paying_clears_it():
    ward = owed("ward", sets=sets(ward=True), unpaid_sets=sets(ward=None))
    book_ = known(made((ward,), (fee("ward", 6),), states=("ward",)))
    assert stands(turned(begun(book_, hair=6), book_), "ward") is True
    short = turned(begun(book_, states={"ward": True}, hair=5), book_)
    assert stands(short, "ward") is None and has(short) == 5


def by_days(save: Save, catalogue: Catalogue, days: int, visits: bool) -> list[tuple[int, Fraction]]:
    """Each day of the season that something was paid on, and how much."""
    paid = list[tuple[int, Fraction]]()
    for day in range(2, days + 1):
        before, now = has(save), FIRST + (day - 2) * DAY
        save = advance(save, catalogue, now).save
        if has(save) != before:
            paid.append((day, before - has(save)))
        save = visit(save, catalogue, now + 60, True).save if visits else save
    return paid


def test_a_sixteen_day_season_pays_at_the_turn_and_on_the_tenth_day_and_the_second_only_if_the_player_came():
    book_ = known(made((owed("a"), owed("b", pays=frozenset({Due.TURN}))), (fee("a", 2), fee("b", 1))))
    save = turned(begun(book_, hair=30), book_)
    assert has(save) == 27
    assert by_days(save, book_, 16, True) == [(10, 2)] and by_days(save, book_, 16, False) == []
    assert by_days(save, book_, 24, True) == [(10, 2), (17, 2), (24, 2)]


def test_a_way_cut_anywhere_gives_the_same_save():
    lines = (owed("a", unpaid_sets=sets(poor=True)), owed("work"), owed("b", off=(EffectId("drip"),), order=3))
    book_ = known(made(lines, (fee("a", 5), hours("work", 30), fee("b", 4), rate("drip", On.STORE, "hair", Fraction(1, 100))), states=("poor",)))
    save = visit(turned(begun(book_, hair=10), book_), book_, FIRST + 3 * DAY + 5, True).save
    end = FIRST + 11 * DAY + 777
    whole = advance(save, book_, end).save
    assert whole.economy.unpaid
    for cuts in ((FIRST + 8 * DAY,), (FIRST + 8 * DAY - 1, FIRST + 8 * DAY + 1), tuple(range(save.economy.time, end, 50_003))):
        cut = save
        for at in cuts:
            cut = advance(cut, book_, at).save
        assert advance(cut, book_, end).save == whole


def test_an_unpaid_line_turns_rates_off_and_on_and_a_card_off_and_holds_a_state_until_it_is_paid():
    old = rate("old", On.STORE, "sap", 1)
    drip = replace(rate("drip", On.STORE, "sap", 2), takes_over=(old.id,))
    slip = rate("slip", On.STORE, "mud", 1)
    line = owed("a", joins=Atom(Fact.DONE, "bed", Op.TRUE), off=(drip.id, CardId("bed")), on=(slip.id,), holds=(StateId("gap"),),
                pays=frozenset({Due.TURN, Due.DAY_10}))
    book_ = known(made((line,), (fee("a", 6), drip, old, slip), cards=(job("bed", 1),), states=("shut",),
                       rules={"gap": Not(ALWAYS), "clean": Atom(Fact.DONE, "bed", Op.TRUE)}))
    save = begun(book_, hair=5, sap=0, mud=0)
    save = replace(save, economy=replace(save.economy, cards={CardId("bed"): CardState(stage=1)}))
    paid = turned(replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("hair"): put(units(6), 0)})), book_)
    assert (bool(stands(paid, "gap")), stands(paid, "clean")) == (False, True)
    later = advance(paid, book_, NOW + 3600).save
    assert has(later, "sap") == 2 + has(paid, "sap") and has(later, "mud") == 0
    short = turned(save, book_)
    assert late(short) == {"a"} and (stands(short, "gap"), bool(stands(short, "clean"))) == (True, False)
    later = advance(short, book_, NOW + 3600).save
    assert has(later, "sap") == 1 + has(short, "sap") and has(later, "mud") == 1
    rich = replace(later, economy=replace(later.economy, stores={**later.economy.stores, StoreId("hair"): put(units(6), later.economy.time)}))
    rich = visit(rich, book_, FIRST + 6 * DAY, True).save
    again = advance(rich, book_, FIRST + 8 * DAY).save
    assert not late(again) and has(again) == 0 and (bool(stands(again, "gap")), stands(again, "clean")) == (False, True)


def test_hours_are_owed_and_never_short():
    book_ = known(made((owed("dig"),), (hours("dig", 30),)))
    save = turned(begun(book_), book_)
    assert [(c.source, c.whole) for c in save.economy.claims] == [("dig", 30 * 3600)] and not late(save)


def test_a_rate_the_bill_names_is_charged_by_nothing_else():
    each = replace(fee("a", 6), per=Per.EACH, each=(CardTarget(CardId("bed"), None),))
    book_ = known(made((owed("a", joins=flag("never")),), (each,), cards=(job("bed", 1, when=flag("shut")),), states=("shut",)))
    save = with_mix(begun(book_, states={"shut": True}, hair=9), "m", bed=10_000)
    done = advance(save, book_, 3 * 3600).save
    assert state_of(done.economy, CardId("bed")).stage == 1 and has(done) == 9


def test_all_the_bill_can_take_at_once_is_one_cost_to_the_cap():
    lines = (owed("a", order=1), owed("b", order=2))
    book_ = known(made(lines, (fee("a", 40), fee("b", 20))))
    save = begun(book_, hair=0)
    assert cap(town_now(save.economy, book_, facts_of(save, book_, Seam())), StoreId("hair")) == units(60)


def test_a_card_that_is_the_payment_starts_afresh_and_is_missed_only_at_its_seasons_end():
    line = owed("shoes", "shoe", seasons=frozenset({"clear"}), unpaid_sets=sets(slipped=True), back=(CardId("shoe"),))
    book_ = known(made((line,), (), cards=(job("shoe", 1, again=EachSeason("clear")),), states=("slipped",)))
    save = begun(book_, "still")
    save = replace(save, economy=replace(save.economy, cards={CardId("shoe"): CardState(stage=1)}))
    clear = turned(save, book_, "clear")
    assert state_of(clear.economy, CardId("shoe")).stage == 0 and not late(clear) and stands(clear, "slipped") is None
    gone = turned(clear, book_, "drift", 200)
    assert late(gone) == {"shoes"} and stands(gone, "slipped") is True
    shod = replace(clear, economy=replace(clear.economy, cards={CardId("shoe"): CardState(stage=1)}))
    kept = turned(shod, book_, "drift", 200)
    assert not late(kept) and stands(kept, "slipped") is None


def guard(name: str, other: str) -> Question:
    cost = tuple(Case(when, (replace(fee(f"{name}/{n}", n), per=Per.ONCE),))
                 for when, n in ((Atom(Fact.STATE, other, Op.IS, "dust"), 9), (ALWAYS, 6)))
    none, dust = (Answer(AnswerId(a), (), ALWAYS, (), c, (), sets(**{f"o_{name}": a, name: a})) for a, c in (("none", ()), ("dust", cost)))
    return replace(question(f"o_{name}"), when=flag("never"), answers=(none, dust))


def guards(*names: str) -> tuple[BillLine, ...]:
    return tuple(owed(name, f"o_{name}", n, Not(Atom(Fact.STATE, name, Op.IS, "none")), leaves=Atom(Fact.STATE, name, Op.IS, "none"),
                      unpaid_sets=sets(**{name: "none"}), back=OfferId(f"o_{name}")) for n, name in enumerate(names))


def with_guards() -> Catalogue:
    out = made(guards("food", "wood"), (rate("hair_in", On.STORE, "hair", 1, when=flag("never")),),
               questions=(guard("food", "wood"), guard("wood", "food")))
    choice = {StateId(s): replace(story.state(s, StateKind.CHOICE), values=("none", "dust")) for s in ("food", "wood", "o_food", "o_wood")}
    return known(replace(out, states={**out.states, **choice}))


def test_a_guard_costs_its_answer_and_counts_only_the_guards_before_it():
    book_, both = with_guards(), {"food": "dust", "wood": "dust"}
    assert has(turned(begun(book_, states=both, hair=20), book_)) == 5
    short = turned(begun(book_, states=both, hair=8), book_)
    assert has(short) == 2 and stands(short, "food") == "dust" and stands(short, "wood") == "none"


def test_a_guard_that_went_short_costs_the_next_one_no_more():
    book_ = with_guards()
    save = begun(book_, states={"food": "dust", "wood": "dust"}, hair=6)
    save = replace(save, economy=replace(save.economy, orders=replace(save.economy.orders, bill=(BillId("wood"),))))
    got = turned(save, book_)
    assert (stands(got, "wood"), stands(got, "food"), has(got)) == ("dust", "none", 0)



def on_screen(hair: int) -> tuple[Catalogue, Save]:
    """The turn has asked about the guard again, so the bill passed its line over."""
    book_ = with_guards()
    food = replace(book_.questions[OfferId("o_food")], again=Atom(Fact.STATE, "season", Op.IS, "drift"), left=Left({}, True, (), ()),
                   changes=book_.questions[OfferId("o_food")].answers)
    book_ = known(replace(book_, questions={**book_.questions, food.id: food}))
    save = begun(book_, states={"food": "dust", "o_food": "dust", "wood": "none"}, hair=hair)
    was = Answered(AnswerId("dust"), Reply.YES, save.story.season.turned)
    save = turned(replace(save, story=replace(save.story, answered={food.id: was})), book_)
    assert food.id in save.story.asked and has(save) == hair and not late(save)
    seen = {food.id: replace(save.story.asked[food.id], seen=save.story.season.turned)}
    return book_, replace(save, story=replace(save.story, asked=seen))


def test_a_question_asked_again_is_passed_over_and_the_bill_takes_the_line_when_it_is_left():
    book_, save = on_screen(20)
    assert has(advance(save, book_, FIRST).save) == 20
    left = visit(save, book_, FIRST + 60, True).save
    assert has(left) == 14 and has(visit(left, book_, FIRST + DAY + 60, True).save) == 14


def test_an_answer_given_again_is_the_payment():
    book_, save = on_screen(20)
    done = act(save, book_, NOW + 60, GiveAnswer(OfferId("o_food"), AnswerId("dust")), save.actions)
    assert isinstance(done, Done) and has(done.save) == 14
    assert has(advance(done.save, book_, FIRST + 60).save) == 14


def test_the_first_still_is_paid_once_on_the_first_visit_after_the_lift():
    book_ = known(made((owed("a"),), (fee("a", 2),)))
    still = turned(begun(book_, hair=30), book_, "still")
    assert has(still) == 30
    lifted = visit(story.with_states(still, lift=True), book_, 200, True).save
    assert has(lifted) == 30
    after = visit(lifted, book_, 300, True).save
    assert has(after) == 28 and has(visit(after, book_, 400, True).save) == 28
    assert by_days(after, book_, 18, True) == []
    clear = turned(after, book_, "clear", 500)
    assert has(clear) == 26 and by_days(clear, book_, 12, True) == [(10, 2)]


def test_the_bill_ends_and_what_a_payment_brings_back_comes_back():
    ward = owed("ward", sets=sets(ward=True), unpaid_sets=sets(ward=None), holds=(StateId("gap"),))
    book_ = known(made((ward, owed("dig", order=2)), (fee("ward", 6), hours("dig", 30)), states=("ward",), rules={"gap": Not(ALWAYS)}))
    save = turned(begun(book_, hair=1), book_)
    assert late(save) == {"ward"} and stands(save, "gap") is True and save.economy.claims
    over = advance(story.with_states(save, o_go_on=True), book_, 200).save
    assert not late(over) and stands(over, "ward") is True and not stands(over, "gap") and not over.economy.claims


def test_an_open_build_takes_its_hair_before_a_line_does():
    stakes = replace(job("wall_stakes", 1, needs={"wolf_hair": 5}), when=flag("shut"))
    book_ = known(made((owed("a"),), (fee("a", 6, "wolf_hair"),), cards=(stakes,), states=("shut",)))
    short = turned(begun(book_, states={"shut": True}, wolf_hair=10), book_)
    assert late(short) == {"a"} and has(short, "wolf_hair") == 5
    assert not late(turned(begun(book_, states={"shut": True}, wolf_hair=11), book_))
