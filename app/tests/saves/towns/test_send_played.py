"""A walk of the real sheets over HTTP and a real Postgres, from the board to the coming home."""
from dataclasses import replace
from typing import Any

from sqlalchemy import update

from ashfall_app.db.tables import towns
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StretchId
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.saves.towns.conftest import Town
from tests.story.conftest import made
from tests.story.small import with_states

__all__ = ["made"]
WALK, FUEL, BROUGHT = "carry_fuel", StoreId("peat"), StoreId("fuel_at_the_post")
"""The first walk of the sheets that has hours of its own, brings something and has one way to end. It is a day long."""


def ready(made: Catalogue) -> Save:
    """A game past its opening, moved to where the walk is open, with fuel for two trips."""
    save = past_opening(new_save(made, 7, 20 * HOUR), made)
    save = replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iii-5")}),
                   economy=replace(save.economy, stores={**save.economy.stores, FUEL: put(units(200), 0)}))
    return settled(with_states(save, seam="held", told_now="whole", post_way="keep", fuel_way="peat"), made, Seam())


def card(view: dict[str, Any]) -> dict[str, Any]:
    return next(c for c in view["cards"] if c["card"] == WALK)


def test_a_walk_is_asked_about_sent_and_comes_home_with_what_it_brought(town: Town, made: Catalogue):
    def there(store: StoreId) -> int:
        held = town.save().economy.stores.get(store)
        return held.start_value if held else 0

    town.serve(catalogue=made)
    town.post("", {"second_of_day": 75600})
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(ready(made))))
    assert not card(town.open()["view"])["out"] and there(BROUGHT) == 0
    asked = town.post("/party", {"after": 0, "card": WALK, "person_ids": ["player"]}).json()
    assert asked["kind"] == "party" and asked["party"]["blocked"] is None and asked["party"]["trip"] == 24 * HOUR
    nobody = town.act({"kind": "send", "card": WALK, "person_ids": []}, 0)
    assert (nobody["kind"], nobody["why"]) == ("refused", "party_size")

    v = town.act({"kind": "send", "card": WALK, "person_ids": ["player"]}, 0)["view"]
    assert [p["id"] for p in card(v)["out"]] == ["player"] and card(v)["one_tap"] == "stop"
    assert there(FUEL) == units(200 - 96)
    v = town.act({"kind": "send", "card": WALK, "person_ids": []}, v["actions"])["view"]
    assert [p["id"] for p in card(v)["out"]] == ["player"] and card(v)["one_tap"] is None

    assert there(BROUGHT) == 0
    town.game.clock.tick(24 * HOUR + 60)
    assert not card(town.open()["view"])["out"] and there(BROUGHT) == units(1) and there(FUEL) == units(200 - 96)
