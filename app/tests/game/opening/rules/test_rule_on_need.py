"""A rule that waits on a need (SC75): it comes on and lets go at the need's own two levels, and goes when the needs do."""
import json
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.asked import action
from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.requests import SetRules as Sent
from ashfall_app.design.cards import ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, On, Per, PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, StateId
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, AmountMark, NeedIs, OnStore, Otherwise, Rule, SeasonIs, TapRule
from ashfall_app.economy.cards import state_of
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.work import Named
from tests.economy.small import HOUR, line, rate
from tests.game.joined import start
from tests.game.opening.cut_in.test_cut_in import MEAL, NAP, made as jobs_made
from tests.story import small

DOZE, CHOP = CardId("doze"), CardId("chop")
TIRED, HUNGRY = NeedIs(StateId("tired")), NeedIs(StateId("hungry"))
DOZING, CHOPPING = (Mix(MixId(f"m_{c}"), c, (CardShare(c, 10_000),)) for c in (DOZE, CHOP))
LET_GO = 7 * HOUR // 2 + 1
AGAIN = LET_GO + 3 * HOUR + 2
TURNS = ((0, False), (2 * HOUR - 1, False), (2 * HOUR, True), (LET_GO - 1, True), (LET_GO, False), (AGAIN - 1, False), (AGAIN, True))
"""Energy starts at 5, goes down by one an hour and up by two while somebody dozes. Tired begins at 3 and ends past 6, so a second later,
by when there is two seconds' more to lose."""


def a_line(name: CardId, makes: Mapping[str, int], takes: Mapping[str, int] | None = None) -> Card:
    return replace(line(name, makes, takes), brings={StoreId(s): Fraction(n) for s, n in makes.items()}, stretch=OPENING, doer=ByCrew(PersonTarget(PLAYER)), work_hh=(Case(ALWAYS, Fraction(1)),))


def made(hungry_opens: bool = True) -> Catalogue:
    got = jobs_made()
    lines = (a_line(DOZE, {"energy": 3}), a_line(CHOP, {"dry_wood": 1}))
    tires = rate("tires", On.NEED, "energy", 1)
    room = rate("room", On.CAP, "energy", 10, Per.STANDING, Do.SET)
    pile = rate("pile", On.CAP, "dry_wood", 10, Per.STANDING, Do.SET)
    needs = tuple(replace(n, told=replace(n.told, opens=small.flag("never"))) if n.told and n.told.state == "hungry" and not hungry_opens else n for n in got.needs)
    return replace(got, cards={**got.cards, **{c.id: c for c in lines}}, effects={**got.effects, tires.id: tires, room.id: room, pile.id: pile}, needs=needs,
                   states={**got.states, StateId("never"): small.state("never")}, stores=got.stores | {StoreId("dry_wood")})


def begun(catalogue: Catalogue, energy: int = 5) -> Save:
    save = start(catalogue, energy=energy, fullness=9)
    economy = replace(save.economy, mixes=(DOZING, CHOPPING), days={PLAYER: Day(CHOPPING.id)})
    return visit(replace(save, economy=economy), catalogue, 0, True).save


def ruled(catalogue: Catalogue, *rules: Rule, energy: int = 5) -> Save:
    got = act(save := begun(catalogue, energy), catalogue, 0, SetRules(PLAYER, rules), save.actions)
    assert isinstance(got, Done), got
    return got.save


def on(save: Save, catalogue: Catalogue) -> bool:
    return view(save, catalogue).days[0].on == 0


def test_it_comes_on_and_lets_go_at_the_needs_own_levels_with_nobody_looking() -> None:
    catalogue = made()
    save = ruled(catalogue, MixRule(TIRED, DOZING.id))
    assert [(at, on(advance(save, catalogue, at).save, catalogue)) for at, _ in TURNS] == list(TURNS)


def test_a_look_on_the_way_changes_nothing() -> None:
    catalogue = made()
    save = whole = ruled(catalogue, MixRule(TIRED, DOZING.id))
    for at in (HOUR, 2 * HOUR + 1, 3 * HOUR, LET_GO + 60, 5 * HOUR, 8 * HOUR):
        save = visit(save, catalogue, at, True).save
        assert on(save, catalogue) == on(advance(whole, catalogue, at).save, catalogue)
    alone = advance(whole, catalogue, 8 * HOUR).save.economy
    assert (save.economy.stores, save.economy.days) == (alone.stores, alone.days)


def test_a_card_in_no_mix_is_tapped_while_the_need_lasts_and_no_longer() -> None:
    """An hour of the nap brings five: it is done once for each time that the need comes."""
    catalogue = made()
    save = ruled(catalogue, TapRule(TIRED, NAP))

    def naps(hours: int) -> int:
        return advance(save, catalogue, hours * HOUR).save.economy.cards[NAP].stage if hours > 2 else 0
    assert advance(save, catalogue, 2 * HOUR - 1).save.economy.days[PLAYER].tap is None
    assert advance(save, catalogue, 2 * HOUR).save.economy.days[PLAYER].tap == NAP
    assert [naps(hours) for hours in (3, 6, 7)] == [1, 1, 1]


def test_a_line_is_run_by_a_rule_on_a_need() -> None:
    catalogue = made()
    save = ruled(catalogue, TapRule(TIRED, DOZE), MixRule(Otherwise(), CHOPPING.id), energy=3)
    assert save.economy.days[PLAYER].tap == DOZE and view(save, catalogue).days[0].passed == ()
    assert [advance(save, catalogue, at).save.economy.days[PLAYER].tap for at in (2 * HOUR - 1, 2 * HOUR)] == [DOZE, None]


def test_it_stands_under_a_rule_before_it() -> None:
    catalogue = made()
    save = ruled(catalogue, MixRule(Otherwise(), CHOPPING.id), TapRule(TIRED, NAP), energy=2)
    later = advance(save, catalogue, 5 * HOUR).save
    assert later.economy.days[PLAYER].tap is None and state_of(later.economy, NAP).stage == 0 and view(later, catalogue).days[0].on == 0


def test_a_rule_that_holds_behind_an_earlier_one_is_told_as_holding_and_not_as_the_one_on() -> None:
    catalogue = made()
    rules = MixRule(TIRED, DOZING.id), MixRule(HUNGRY, CHOPPING.id), MixRule(TIRED, CHOPPING.id)
    day = view(ruled(catalogue, *rules, energy=2), catalogue).days[0]
    assert (day.on, day.holding, day.passed) == (0, (0, 2), ())


def test_it_is_passed_over_while_its_card_cant_run() -> None:
    """The nap takes a thing that nobody has, so the rule under it runs."""
    got = made()
    catalogue = replace(got, cards={**got.cards, NAP: replace(got.cards[NAP], inputs=(Case(ALWAYS, {StoreId("quilt"): Fraction(1)}),))}, stores=got.stores | {StoreId("quilt")})
    save = ruled(catalogue, TapRule(TIRED, NAP), MixRule(TIRED, DOZING.id), energy=2)
    assert view(save, catalogue).days[0].running == DOZING.id and save.economy.days[PLAYER].tap is None


def test_a_line_that_cant_run_is_told_as_passed_over() -> None:
    got = made()
    catalogue = replace(got, cards={**got.cards, DOZE: a_line(DOZE, {"energy": 3}, {"quilt": 1})}, stores=got.stores | {StoreId("quilt")})
    day = view(ruled(catalogue, TapRule(TIRED, DOZE), MixRule(Otherwise(), CHOPPING.id), energy=2), catalogue).days[0]
    assert (day.running, day.passed, day.on) == (CHOPPING.id, (0,), 1)


def test_a_need_takes_a_card_that_does_not_meet_it_and_lets_go_at_its_own_level() -> None:
    """The meal gives no energy: the rule keeps it in the hands while tired lasts, a look on the way changes nothing, and a level past the need's own lets it go."""
    catalogue = made()
    save = ruled(catalogue, TapRule(TIRED, MEAL))
    assert advance(save, catalogue, 2 * HOUR - 1).save.economy.days[PLAYER].tap is None
    came = advance(save, catalogue, 2 * HOUR).save
    assert came.economy.days[PLAYER].tap == MEAL
    alone = advance(save, catalogue, 3 * HOUR).save.economy
    looked = save
    for at in (HOUR, 2 * HOUR, 2 * HOUR + 1, 2 * HOUR + 60, 3 * HOUR):
        looked = visit(looked, catalogue, at, True).save
    assert (looked.economy.stores, looked.economy.days) == (alone.stores, alone.days)
    at_three = advance(save, catalogue, 3 * HOUR + 60).save
    full = {**at_three.economy.stores, StoreId("energy"): begun(catalogue, energy=9).economy.stores[StoreId("energy")]}
    rested = visit(replace(at_three, economy=replace(at_three.economy, stores=full)), catalogue, 3 * HOUR + 60, True).save
    later = advance(rested, catalogue, 5 * HOUR).save
    assert later.economy.days[PLAYER].on == () and later.economy.days[PLAYER].tap is None


@pytest.mark.parametrize("rule", [MixRule(HUNGRY, DOZING.id), TapRule(HUNGRY, MEAL), MixRule(NeedIs(StateId("nothing")), DOZING.id)],
                         ids=["unopened, a mix", "unopened, its card", "no such need"])
def test_what_cant_be_asked_is_refused(rule: Rule) -> None:
    catalogue = made(hungry_opens=False)
    got = act(save := begun(catalogue), catalogue, 0, SetRules(PLAYER, (rule,)), save.actions)
    assert isinstance(got, Refusal) and got.why is Why.BAD_SHAPE


WET, FULL, EMPTY = SeasonIs("wet"), OnStore(StoreId("dry_wood"), True, AmountMark(units(9)), AmountMark(units(5))), OnStore(StoreId("dry_wood"), False, AmountMark(units(5)), AmountMark(units(9)))


@pytest.mark.parametrize(("rule", "taken"), [
    (TapRule(TIRED, NAP, EMPTY), True), (TapRule(EMPTY, NAP, TIRED), True), (TapRule(EMPTY, MEAL, HUNGRY), True),
    (TapRule(TIRED, MEAL, EMPTY), True), (TapRule(EMPTY, MEAL, TIRED), True), (TapRule(TIRED, MEAL), True), (MixRule(TIRED, DOZING.id, HUNGRY), True),
    (MixRule(TIRED, DOZING.id, TIRED), False), (MixRule(EMPTY, DOZING.id, FULL), False), (MixRule(Otherwise(), DOZING.id, TIRED), False),
    (MixRule(TIRED, DOZING.id, NeedIs(StateId("nothing"))), False), (MixRule(TIRED, DOZING.id, WET), False)],
    ids=["meets it", "meets the second", "hungry", "meets neither, first", "meets neither, second", "a need alone", "two needs", "a need twice", "a store twice", "beside otherwise",
         "no such need", "no such season"])
def test_two_things_are_taken_that_differ_whatever_the_card_meets(rule: Rule, taken: bool) -> None:
    catalogue = made()
    got = act(save := begun(catalogue), catalogue, 0, SetRules(PLAYER, (rule,)), save.actions)
    assert isinstance(got, Done) if taken else isinstance(got, Refusal) and got.why is Why.BAD_SHAPE


def test_the_page_is_told_which_of_the_two_does_not_hold() -> None:
    """Of the first rule the second; of the next the first, which goes before; the last holds."""
    catalogue = made()
    rules = MixRule(TIRED, DOZING.id, HUNGRY), MixRule(HUNGRY, DOZING.id, TIRED), MixRule(HUNGRY, DOZING.id, FULL), MixRule(TIRED, DOZING.id, EMPTY)
    day = view(advance(ruled(catalogue, *rules, energy=2), catalogue, 1).save, catalogue).days[0]
    assert (day.holding, day.and_waits) == ((3,), (0,))


def test_the_form_is_offered_each_need_that_has_opened_with_the_cards_that_meet_it() -> None:
    every, fewer = made(), made(hungry_opens=False)
    assert [(n.state, n.cards) for n in view(begun(every), every).rule_needs] == [("hungry", (MEAL,)), ("tired", (NAP, DOZE))]
    assert [n.state for n in view(begun(fewer), fewer).rule_needs] == ["tired"]


def test_it_is_the_same_all_the_way_round() -> None:
    catalogue = made()
    when = {"kind": "need", "need": "tired"}
    sent = Sent.model_validate({"kind": "set_rules", "owner": PLAYER, "rules": [{"kind": "mix", "when": when, "mix": DOZING.id}, {"kind": "tap", "when": when, "card": NAP}]})
    got = act(save := begun(catalogue), catalogue, 0, action(sent, catalogue), save.actions)
    assert isinstance(got, Done), got
    assert json.loads(encode(got.save))["economy"]["days"][PLAYER]["rules"][0]["when"] == {"is": "need", "state": "tired"}
    back = decode(encode(got.save))
    assert back == got.save and back.economy.days[PLAYER].rules == (MixRule(TIRED, DOZING.id), TapRule(TIRED, NAP))
    seen = view(back, catalogue)
    names = {**seen.names, **{(Named.CARD, c): f"the {c}" for c in catalogue.cards}, **{(Named.STORE, s): f"the {s}" for s in catalogue.stores}, (Named.PERSON, PLAYER): "the player"}
    shown = wire_view(replace(seen, cards=(), stores=(), names=names)).model_dump(mode="json")
    assert [r["when"] for r in shown["days"][0]["rules"]] == [{**when, "name": "{pct}"}] * 2
    assert shown["days"][0]["rules"][1]["name"] == "the nap"
    assert shown["rule_needs"][1] == {"need": "tired", "name": "{pct}", "met_by": [{"id": c, "name": f"the {c}"} for c in (NAP, DOZE)]}
    with pytest.raises(ValueError):
        Sent.model_validate({"kind": "set_rules", "owner": PLAYER, "rules": [{"kind": "mix", "when": {**when, "name": "x"}, "mix": "m"}]})
