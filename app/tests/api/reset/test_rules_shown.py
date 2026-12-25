"""A day's rules on the wire: each kind by its own `kind`, and which of them were passed over."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.economy.state import MixRule, Otherwise, SeasonIs, StoreLevel, StoreShares
from ashfall_app.engine.core.ids import MixId
from ashfall_app.game.work import Named
from tests.api.reset.view_made import STORE, made_view


def test_each_kind_of_rule_reaches_the_page():
    view = made_view()
    m = MixId("m1")
    rules = (MixRule(StoreLevel(STORE, True, 9, 7), m), MixRule(StoreShares(STORE, True, 9000, 7000), m), MixRule(SeasonIs("wet"), m), MixRule(Otherwise(), m))
    day = replace(view.days[0], rules=rules, passed=(1,))
    [sent] = wire_view(replace(view, days=(day,))).model_dump(mode="json")["days"]
    assert [r["when"] for r in sent["rules"]] == [
        {"kind": "store", "store": STORE, "over": True, "level_units": 9, "until_units": 7, "name": view.names[Named.STORE, STORE]},
        {"kind": "share", "store": STORE, "over": True, "share": 9000, "until_share": 7000, "name": view.names[Named.STORE, STORE]},
        {"kind": "season", "season_id": "wet", "name": "The wet weeks"}, {"kind": "otherwise"}]
    assert sent["passed"] == [1]
