"""When a store that has room is full."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import StoreShare
from ashfall_app.economy.steps import Forecast
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.api import advance, forecast, goals, view
from tests.economy.small import DAY, HOUR, rate
from tests.game.joined import book, start


def test_a_store_fills_when_it_says_and_one_that_is_full_already_says_nothing() -> None:
    """Room for ten at one an hour, and nothing that takes any."""
    made = book()
    cap = rate("room", On.CAP, "fat", 10, Per.STANDING, Do.SET)
    drip = rate("drip", On.STORE, "fat", 1)
    made = replace(made, effects={**made.effects, cap.id: cap, drip.id: drip})
    fat = StoreId("fat")
    got = forecast(start(made, fat=4), made, DAY)
    assert isinstance(got, Forecast) and got.fills[fat] == 6 * HOUR
    kept = [advance(start(made, fat=4), made, at).save.economy.stores[fat].start_value for at in (6 * HOUR - 1, 6 * HOUR, 7 * HOUR)]
    assert kept[0] < kept[1] == kept[2]
    full = forecast(start(made, fat=10), made, DAY)
    assert isinstance(full, Forecast) and fat not in full.fills


def test_the_page_says_when_it_fills_when_it_is_out_and_when_a_job_is_done_by_the_story_s_clock() -> None:
    """SC23, SC46: looked at three hours in, each is said for the moment it comes, however long the game has been played."""
    made = book()
    cap, drip, leak = rate("room", On.CAP, "fat", 10, Per.STANDING, Do.SET), rate("drip", On.STORE, "fat", 1), rate("leak", On.STORE, "strips", -1)
    town = Screen("pages", "town", ALWAYS, {"name": "the town"})
    made = replace(made, effects={**made.effects, **{e.id: e for e in (cap, drip, leak)}}, screens=(*made.screens, town),
                   stores=made.stores | {StoreId("fat"), StoreId("strips")})
    save = advance(start(made, fat=4, strips=8), made, 3 * HOUR).save
    got = view(save, made)
    stores = {s.store: (s.fills_at, s.empties_at) for s in got.stores}
    assert (stores[StoreId("fat")], stores[StoreId("strips")]) == ((6 * HOUR, None), (None, 8 * HOUR))
    [ready] = [c.ready_at for c in got.cards if c.card == "wall"]
    assert [f.at for f in advance(save, made, DAY).finished if f.card == "wall"][0] == ready


def test_no_goal_is_a_share_of_the_room_that_a_store_holds_already() -> None:
    """847: room for ten. Drained from thirty there is no share to wait for; filled from four, those above four."""
    made = book()
    cap, fat = rate("room", On.CAP, "fat", 10, Per.STANDING, Do.SET), StoreId("fat")

    def shares(by: int, there: int) -> list[int]:
        flow = rate("flow", On.STORE, "fat", by)
        town = replace(made, effects={**made.effects, cap.id: cap, flow.id: flow}, stores=made.stores | {fat})
        return [g.until.share_bp for g in goals(start(town, fat=there), town) if isinstance(g.until, StoreShare) and g.until.store == fat]

    assert (shares(-1, 30), shares(1, 4)) == ([], [5_000, 7_500, 10_000])
