"""The cart's size, picked on the road's page (SC30, EN144): the order, when it can be given, and what the page is told, on the compiled
sheets."""
from dataclasses import replace

from pydantic import TypeAdapter

from ashfall_app.api.game import asked, requests
from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.work import Setting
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


def picker(save: Save, made: Catalogue) -> Setting:
    (sent,) = [r for r in wire_view(shown(save, made, Seam())).roads if r.road == "post"]
    assert sent.setting is not None
    return sent.setting


def test_before_its_time_it_is_refused_and_the_road_has_no_picker(made: Catalogue) -> None:
    save = raided_town(made)
    got = act(save, made, 0, SizeCarts(True), save.actions)
    assert isinstance(got, Refusal) and got.why is Why.GONE
    assert [r.setting for r in wire_view(shown(save, made, Seam())).roads if r.road == "post"] == [None]


def test_a_raid_takes_what_is_on_the_cart_that_runs(made: Catalogue) -> None:
    """Half of a big cart's load and all of a small one's, of the forty that there is."""
    big = sizing_town(made)
    small = sized(big, made, True)
    assert [units(n) for n in (20, 40, 20)] == [road(s, made).loses[0][1] for s in (big, small, sized(small, made, False))]


def test_the_order_comes_over_the_wire_and_both_sentences_hold_their_numbers_under_either_choice(made: Catalogue) -> None:
    sent = TypeAdapter(requests.Action).validate_python({"kind": "size_carts", "small": True})
    assert asked.action(sent, made) == SizeCarts(True)
    big = sizing_town(made)
    before, after = picker(big, made), picker(sized(big, made, True), made)
    assert (before.setting, before.option, after.option) == ("cart_size", "big", "small")
    assert [o.option for o in before.options] == ["big", "small"] and before.options == after.options
    first, second = (o.effect for o in before.options)
    often = made.effects["ii-6/r_cart_often"].amount
    assert first is not None and second is not None and "50%" in first and f"{often}x" in second
    assert "{" not in first + second and "[?]" not in first + second
    assert before.name and all(o.name for o in before.options)


def test_a_road_with_only_the_picker_is_listed(made: Catalogue) -> None:
    save = sizing_town(made)
    unraided = replace(save, story=replace(save.story, seen={k: v for k, v in save.story.seen.items() if k != "raid_2"}))
    wordless = replace(made, screens=tuple(s for s in made.screens if s.fields.get("page") != "road:post"))
    (sent,) = [r for r in wire_view(shown(unraided, wordless, Seam())).roads if r.road == "post"]
    assert (sent.forecast, sent.posted, sent.setting is not None) == (False, [], True)
