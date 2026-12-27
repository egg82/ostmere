"""The cut-in on the opening's own sheets: the queue runs a line, what stands behind it is stuck, and a cure is tapped."""
from dataclasses import replace
from functools import cache


from ashfall_app.design.ids import BeatId
from ashfall_app.economy.state import CardState, QueuedRun, QueuedTap
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, new_save, visit
from ashfall_app.game.calendar import DAY
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.opening.player import catalogue

LINE, REST, STUCK = CardId("woodcutting"), CardId("rest"), CardId("roast_roots")
"""STUCK takes roots, and there are none and nobody brings any."""


@cache
def cut_at(second: int) -> tuple[Save, Save]:
    """The save as the line has run that long, and as the cure has cut in."""
    made = catalogue()[0]
    save = new_save(made, 7, DAY)
    stores = {**save.economy.stores, StoreId("energy"): put(units(2), 0), StoreId("fullness"): put(units(10), 0)}
    seen = {**save.story.seen, **{BeatId(b): Since(0, 1) for b in ("t_tired", "t_hungry")}}
    orders = replace(save.economy.orders, queue=(QueuedRun(LINE), QueuedTap(STUCK)))
    save = replace(save, economy=replace(save.economy, stores=stores, orders=orders, cards={CardId("knap_edge"): CardState(stage=2)}), story=replace(save.story, seen=seen))
    before = visit(save, made, second, True).save
    got = act(before, made, second, Send(REST, ()), before.actions)
    assert isinstance(got, Done), got
    return before, got.save
