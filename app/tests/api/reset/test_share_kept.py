"""A rule's share from what the page sends, through the game and the text of the save, to what the page is shown (SC75)."""
from dataclasses import replace

from ashfall_app.api.game.asked import action
from ashfall_app.api.game.convert_days import day as wire_day
from ashfall_app.api.game.names import Names
from ashfall_app.api.game.requests import SetRules
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import StoreShares
from ashfall_app.engine.core.ids import MixId, StoreId
from ashfall_app.game.actions import SaveMix
from ashfall_app.game.save import decode, encode
from tests.api.reset.view_made import made_view
from tests.game.test_act import MADE, done, opened


def test_a_share_is_the_same_all_the_way_round() -> None:
    when = {"kind": "share", "store": "ore", "over": True, "share": 10_000, "until_share": 5000}
    sent = SetRules.model_validate({"kind": "set_rules", "owner": PLAYER, "rules": [{"kind": "mix", "when": when, "mix": "kept"}]})
    save = decode(encode(done(opened(), SaveMix(MixId("kept"), (), "kept"), action(sent, MADE))))
    [rule] = save.economy.days[PLAYER].rules
    assert rule.when == StoreShares(StoreId("ore"), True, 10_000, 5000)
    view = made_view()
    names = Names(replace(view, names={**view.names, **{(kind, "ore"): "the ore" for kind, _ in view.names}}))
    shown = wire_day(names, replace(view.days[0], rules=(rule,), passed=(), full=())).model_dump(mode="json")["rules"]
    assert shown == [{"kind": "mix", "when": {**when, "name": "the ore"}, "mix": "kept"}]
