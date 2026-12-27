"""The cart's size, picked on the road's page (SC30, EN144): the order, when it can be given, and what the page is told, on the compiled
sheets."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, SizeCarts, Why
from ashfall_app.game.api import Done, act
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.whole import shown
from ashfall_app.story.state import Since
from tests.game.shown.places.test_road_raid import raided_town, road
from tests.story.conftest import made

__all__ = ["made"]


def sizing_town(made: Catalogue) -> Save:
    """The line's page offers the carts, and there is nothing to take but forty loads of charwood, less than a cart holds."""
    save = raided_town(made)
    story = replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 1) for b in ("post_stands", "Y8")}},
                    opened=save.story.opened | {StretchId(s) for s in ("ii-4", "ii-6")})
    held = {StoreId(s): Segment(0, units(n), 0) for s, n in (("meals", 0), ("charwood", 40))}
    return replace(save, story=story, economy=replace(save.economy, stores={**save.economy.stores, **held}))


def sized(save: Save, made: Catalogue, small: bool) -> Save:
    got = act(save, made, 0, SizeCarts(small), save.actions)
    assert isinstance(got, Done), got
    return got.save


def test_before_its_time_it_is_refused_and_the_road_has_no_picker(made: Catalogue) -> None:
    save = raided_town(made)
    got = act(save, made, 0, SizeCarts(True), save.actions)
    assert isinstance(got, Refusal) and got.why is Why.GONE
    assert [r.settings for r in wire_view(shown(save, made, Seam())).roads if r.road == "post"] == [[]]


def test_a_raid_takes_what_is_on_the_cart_that_runs(made: Catalogue) -> None:
    """Half of a big cart's load and all of a small one's, of the forty that there is."""
    big = sizing_town(made)
    small = sized(big, made, True)
    assert [units(n) for n in (20, 40, 20)] == [road(s, made).loses[0][1] for s in (big, small, sized(small, made, False))]
