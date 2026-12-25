"""A day's rules on the wire: each kind by its own `kind`, and which of them were passed over."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.asked import action
from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.convert_days import day as wire_day
from ashfall_app.api.game.names import Names
from ashfall_app.api.game.requests import SetRules
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Otherwise, SeasonIs, ShareMark, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import SaveMix, SetRules as Asked
from ashfall_app.game.api import advance
from ashfall_app.game.save import decode, encode
from ashfall_app.game.work import Named
from tests.api.reset.view_made import STORE, made_view
from tests.economy.small import HOUR
from tests.game.test_act import MADE, NOON, done, opened


def test_each_kind_of_rule_reaches_the_page():
    view = made_view()
    m = MixId("m1")
    rules = (MixRule(OnStore(STORE, True, AmountMark(9), AmountMark(7)), m), MixRule(OnStore(STORE, True, ShareMark(9000), ShareMark(7000)), m), MixRule(SeasonIs("wet"), m), MixRule(Otherwise(), m))
    day = replace(view.days[0], rules=rules, passed=(1,))
    [sent] = wire_view(replace(view, days=(day,))).model_dump(mode="json")["days"]
    assert [r["when"] for r in sent["rules"]] == [
        {"kind": "store", "store": STORE, "over": True, "comes_on": {"kind": "units", "units": 9}, "lets_go": {"kind": "units", "units": 7}, "name": view.names[Named.STORE, STORE]},
        {"kind": "store", "store": STORE, "over": True, "comes_on": {"kind": "share", "share": 9000}, "lets_go": {"kind": "share", "share": 7000}, "name": view.names[Named.STORE, STORE]},
        {"kind": "season", "season_id": "wet", "name": "The wet weeks"}, {"kind": "otherwise"}]
    assert sent["passed"] == [1]


def test_a_share_is_the_same_all_the_way_round() -> None:
    """From what the page sends, through the game and the text of the save, to what the page is shown."""
    when = {"kind": "store", "store": "ore", "over": True, "comes_on": {"kind": "share", "share": 10_000}, "lets_go": {"kind": "share", "share": 5000}}
    sent = SetRules.model_validate({"kind": "set_rules", "owner": PLAYER, "rules": [{"kind": "mix", "when": when, "mix": "kept"}]})
    save = decode(encode(done(opened(), SaveMix(MixId("kept"), (), "kept"), action(sent, MADE))))
    [rule] = save.economy.days[PLAYER].rules
    assert rule.when == OnStore(StoreId("ore"), True, ShareMark(10_000), ShareMark(5000))
    view = made_view()
    names = Names(replace(view, names={**view.names, **{(kind, "ore"): "the ore" for kind, _ in view.names}}))
    shown = wire_day(names, replace(view.days[0], rules=(rule,), passed=(), full=())).model_dump(mode="json")["rules"]
    assert shown == [{"kind": "mix", "when": {**when, "name": "the ore"}, "and_when": None, "mix": "kept"}]


def test_two_things_are_the_same_all_the_way_round() -> None:
    first = {"kind": "store", "store": "ore", "over": True, "comes_on": {"kind": "share", "share": 5000}, "lets_go": {"kind": "units", "units": 5}}
    second = {**first, "store": "food", "over": False, "comes_on": {"kind": "units", "units": 1}}
    season = {"kind": "season", "season_id": "wet"}
    for when, rule in ((first, {"kind": "mix", "mix": "kept", "when": first, "and_when": second}), (season, {"kind": "tap", "card": "c", "when": season, "and_when": second})):
        asked = action(SetRules.model_validate({"kind": "set_rules", "owner": PLAYER, "rules": [rule]}), MADE)
        assert isinstance(asked, Asked)
        [got] = asked.rules
        names = Names(replace(view := made_view(), names={**view.names, **{(kind, name): f"the {name}" for kind in Named for name in ("ore", "food", "wet", "c")}}))
        [shown] = wire_day(names, replace(view.days[0], rules=(got,), and_waits=(0,))).model_dump(mode="json")["rules"]
        assert shown["and_when"] == {**second, "name": "the food"} and shown["when"] == {**when, "name": f"the {'ore' if when is first else 'wet'}"}


@pytest.mark.parametrize("rule", [
    {"kind": "tap", "card": "c", "when": {"kind": "season", "season_id": "wet"}}, {"kind": "tap", "card": "c", "when": {"kind": "season", "season_id": "wet"}, "and_when": {"kind": "season", "season_id": "dry"}},
    {"kind": "mix", "mix": "m", "when": {"kind": "need", "need": "tired"}, "and_when": {"kind": "need", "need": "cold", "name": "x"}}, {"kind": "mix", "mix": "m", "when": {"kind": "need", "need": "tired"}, "and_when": {"kind": "otherwise"}}],
    ids=["a tap on a season", "a tap on two", "a name on the second", "otherwise second"])
def test_what_no_page_sends_is_not_read(rule: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        SetRules.model_validate({"kind": "set_rules", "owner": PLAYER, "rules": [rule]})


def test_an_old_saves_amounts_are_the_same_after_an_hour_away() -> None:
    amount = OnStore(StoreId("ore"), False, AmountMark(5), AmountMark(9))
    save = done(opened(), SaveMix(MixId("kept"), (), "kept"))
    day = Day(None, (TapRule(amount, CardId("chore")), MixRule(amount, MixId("kept"))))
    text = encode(replace(save, economy=replace(save.economy, days={PLAYER: day})))
    old = text.replace('"when":{"is":"store",', '"when":{', 1)
    assert old != text
    later = decode(encode(advance(decode(old), MADE, NOON + HOUR).save))
    assert later.economy.time > save.economy.time and later.economy.days[PLAYER].rules == day.rules
