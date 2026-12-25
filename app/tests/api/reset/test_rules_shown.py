"""A day's rules on the wire: each kind by its own `kind`, and which of them were passed over."""
from dataclasses import replace

from ashfall_app.api.game.asked import action
from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.convert_days import day as wire_day
from ashfall_app.api.game.names import Names
from ashfall_app.api.game.requests import SetRules
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Otherwise, SeasonIs, ShareMark, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import SaveMix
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
    assert shown == [{"kind": "mix", "when": {**when, "name": "the ore"}, "mix": "kept"}]


def test_an_old_saves_amounts_are_the_same_after_an_hour_away() -> None:
    amount = OnStore(StoreId("ore"), False, AmountMark(5), AmountMark(9))
    save = done(opened(), SaveMix(MixId("kept"), (), "kept"))
    day = Day(None, (TapRule(amount, CardId("chore")), MixRule(amount, MixId("kept"))))
    text = encode(replace(save, economy=replace(save.economy, days={PLAYER: day})))
    old = text.replace('"when":{"is":"store",', '"when":{', 1)
    assert old != text
    later = decode(encode(advance(decode(old), MADE, NOON + HOUR).save))
    assert later.economy.time > save.economy.time and later.economy.days[PLAYER].rules == day.rules
