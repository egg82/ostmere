"""SC40: what a preview's look hasn't reached goes by the pace of what it saw. Such a time is later than `until`."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.economy.steps import Forecast, Stop
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.api import forecast
from ashfall_app.game.save import Save
from tests.economy.small import DAY, HOUR, rate
from tests.game.joined import book, start

FAT, STRIPS, ORE, WALL = StoreId("fat"), StoreId("strips"), StoreId("ore"), CardId("wall")


def stored(room: int) -> Catalogue:
    """Fat comes in at one an hour, strips go out at one an hour."""
    made = book()
    more = (rate("room", On.CAP, "fat", room, Per.STANDING, Do.SET), rate("drip", On.STORE, "fat", 1), rate("leak", On.STORE, "strips", -1))
    kept = {k: e for k, e in made.effects.items() if k != "tallow"}
    return replace(made, effects={**kept, **{e.id: e for e in more}}, stores=made.stores | {FAT, STRIPS})


def paced(save: Save, made: Catalogue, until: int, stop: Stop | None = None) -> Forecast:
    got = forecast(save, made, until, stop=stop, paced=True)
    assert isinstance(got, Forecast)
    return got


def wall(got: Forecast) -> tuple[int | None, StoreId | None]:
    return next((x.at, x.short_of) for x in got.landings if x.card == WALL)


def test_what_happens_within_the_look_is_said_as_it_happens() -> None:
    made = stored(10)
    got = paced(start(made, fat=4, strips=8), made, DAY)
    assert (got.fills[FAT], got.empties[STRIPS]) == (6 * HOUR, 8 * HOUR)


def test_past_the_look_it_is_what_is_left_by_what_moved() -> None:
    made = stored(100)
    got = paced(start(made, fat=4, strips=40), made, DAY)
    assert got.until == DAY and (got.fills[FAT], got.empties[STRIPS]) == (96 * HOUR, 40 * HOUR)


def test_a_job_past_the_look_goes_by_what_came_to_its_store_and_then_by_the_work_done_on_it() -> None:
    """Two ore at one an hour, then three hours' work: the stage lands at five hours, whether the look ends with half the ore there
    or with two hours of the work done."""
    made = book()
    assert wall(paced(start(made), made, HOUR)) == (5 * HOUR, ORE)
    assert wall(paced(start(made), made, 4 * HOUR))[0] == 5 * HOUR


def test_where_nothing_moved_it_gives_no_time() -> None:
    made = book()
    made = replace(made, effects={k: e for k, e in made.effects.items() if k != "dig"})
    still = replace(made, effects={**made.effects, "room": rate("room", On.CAP, "fat", 10, Per.STANDING, Do.SET)})
    got = paced(start(still, fat=4), still, HOUR)
    assert FAT not in got.fills and FAT not in got.empties and wall(got) == (None, ORE)


def test_a_look_cut_short_goes_by_the_time_it_reached() -> None:
    made = stored(100)
    got = paced(start(made, fat=4, strips=40), made, DAY, stop=lambda: True)
    assert got.until < DAY and got.fills[FAT] == 96 * HOUR
