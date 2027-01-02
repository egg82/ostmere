"""EN73 on the real catalogue: names that are counted from what the save holds already."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, EffectId, PersonId, StateId, StretchId
from ashfall_app.design.saying.sums import Answer, NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState, Hurt, Trip
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import advance, new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.past_opening import past_opening

HOUR = 3600
DAY = 24 * HOUR


def begun(made: Catalogue) -> Save:
    return new_save(made, 7, 20 * HOUR)


def asked(made: Catalogue, save: Save, name: str) -> Answer | None:
    kept = facts_of(save, made, Seam())
    assert isinstance(kept, KeptFacts)
    try:
        return numbers(save, made, Seam())(kept)(Ref("game", (name,), f"game:{name}"))
    except NoNumber:
        return None


def test_the_days_until_somebody_hurt_can_work_are_the_dawns_until_their_days_off_it_are_over(made: Catalogue) -> None:
    save = begun(made)
    first = save.economy.dusk + 12 * HOUR
    hurts = tuple(Hurt(PersonId(who), EffectId(f"ii-2/r_caught_{who}"), save.economy.time, first, first + after * DAY,
                       clears=(StateId(f"{who}_cant"),)) for who, after in (("martin", 8), ("edith", 3)))
    hurt = replace(save, economy=replace(save.economy, hurts=hurts))
    assert [asked(made, hurt, f"rest_days_{who}") for who in ("martin", "edith")] == [9, 4]
    one = replace(hurt, economy=replace(hurt.economy, hurts=hurts[1:]))
    assert [asked(made, one, f"rest_days_{who}") for who in ("martin", "edith")] == [None, 4]


def one_stage(made: Catalogue, save: Save, card: str, days: int) -> Save:
    """The next stage of a party's card, home so many days from now, by the game's own clock."""
    now, name = save.economy.time, CardId(card)
    trip = Trip((PersonId("john"), PersonId("elizabeth")), (), now, now + days * DAY, {})
    before = save.economy.cards.get(name, CardState())
    out = replace(before, work=Segment(now, 0, 0), trip=trip, ends=now + days * DAY)
    gone = advance(replace(save, economy=replace(save.economy, cards={**save.economy.cards, name: out})), made, now + days * DAY + HOUR).save
    assert gone.economy.cards[name].stage == before.stage + 1
    return gone


@pytest.mark.parametrize(("site", "card"), [("road", "post_road"), ("elk", "post_elk"), ("patch", "post_patch")])
def test_r480_the_days_since_the_posts_first_stage_go_on_from_it_when_the_later_ones_are_done(made: Catalogue, site: str, card: str) -> None:
    save = story.with_states(begun(made), site=site, john_is="town", elizabeth_is="town")
    assert asked(made, save, "days_since_post_stage") is None
    first = one_stage(made, save, card, 1)
    assert asked(made, first, "days_since_post_stage") == 0
    second = one_stage(made, first, card, 3)
    assert asked(made, second, "days_since_post_stage") == 3
    last = replace(second, economy=replace(second.economy, cards={**second.economy.cards, CardId(card): CardState(stage=(made.cards[CardId(card)].stages or 0) - 1)}))
    assert asked(made, one_stage(made, last, card, 2), "days_since_post_stage") == 5


def test_r480_only_the_stages_that_a_name_or_a_wait_counts_from_have_a_day_in_the_save(made: Catalogue) -> None:
    posts = {CardId(card): frozenset({1}) for card in ("post_road", "post_elk", "post_patch")}
    assert made.dated == posts | {CardId("warm_ground"): frozenset({1, 2}), CardId("load_house"): frozenset({1, 2, 3, 4})}


def test_the_pack_is_as_many_as_its_state_says_and_none_before_it_comes(made: Catalogue) -> None:
    save = begun(made)
    came = [story.with_states(replace(save, story=replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 0) for b in seen}})))
            for seen in ((), ("wolves_1",), ("wolves_1", "count_1"), ("wolves_1", "count_1", "count_2", "count_3"))]
    assert [asked(made, at, "pack_size") for at in came] == [None, 5, 7, 11]


def test_the_sheets_of_the_map_are_the_first_nights_and_one_for_each_that_the_map_says(made: Catalogue) -> None:
    assert asked(made, begun(made), "map_sheets") == 5


def worked(save: Save, **stages: int) -> Save:
    cards = {**save.economy.cards, **{CardId(card): CardState(stage=n) for card, n in stages.items()}}
    return replace(save, economy=replace(save.economy, cards=cards))


def test_the_deer_are_one_for_each_stage_left_and_twice_that_from_the_next_clears_first_scene(made: Catalogue) -> None:
    save = begun(made)
    assert [asked(made, worked(save, hunt_deer=n), "herd_deer") for n in (0, 2, 6)] == [6, 4, 0]
    two = worked(save, hunt_deer=2)
    assert asked(made, two, "deer_now") == 8
    back = replace(two, story=replace(two.story, seen={**two.story.seen, BeatId("X1"): Since(0, 0)}))
    assert [asked(made, back, name) for name in ("herd_deer", "deer_now")] == [8, 8]


def test_the_pool_has_what_has_not_been_taken_from_it_and_nothing_once_fished_out(made: Catalogue) -> None:
    save = begun(made)
    taken = [replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, "pool:ii-1/r_pool_holds": units(n)})) for n in (0, 24, 30, 60)]
    assert [asked(made, at, "beds_dead_pool") for at in taken] == [60, 36, 30, 0]
    assert asked(made, worked(save, fish_all=5), "beds_dead_pool") == 0


def test_the_loads_of_wood_near_the_camp_are_those_not_yet_cut(made: Catalogue) -> None:
    save = begun(made)
    cut = [replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, "made:cut_wood": units(n)})) for n in (0, 23, 24, 1000, 1440, 9000)]
    assert [asked(made, at, "near_trees_left") for at in cut] == [60, 60, 59, 19, 0, 0]


def stocked(save: Save, **stores: int) -> Save:
    held = {**save.economy.stores, **{StoreId(name): Segment(0, units(n), 0, None) for name, n in stores.items()}}
    return replace(save, economy=replace(save.economy, stores=held))


def cellared(made: Catalogue, use: str) -> Save:
    save = story.with_states(past_opening(begun(made), made), cellar_for=use)
    return been_down(replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("i-4")})))


def been_down(save: Save) -> Save:
    return replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("B12"): since(save.calendar)}))


def test_r478_the_cellars_room_for_roots_is_the_roots_that_still_fit_two_to_a_meal_and_none_over(made: Catalogue) -> None:
    save = cellared(made, "roots")
    top = 72 + 96
    assert [asked(made, stocked(save, roots=top - n), "cellar_room_roots") for n in (0, 1, 2, 5)] == [0, 0, 1, 2]
    assert asked(made, stocked(save, roots=top + 40), "cellar_room_roots") == 0


def test_r478_the_cellars_room_for_strips_is_what_the_store_and_it_still_hold_up_to_its_cap(made: Catalogue) -> None:
    save = cellared(made, "cold")
    held = [stocked(save, meat=meat, smoked_strips=strips) for meat, strips in ((0, 0), (10, 0), (0, 40), (60, 36), (50, 50))]
    assert [asked(made, at, "cellar_room_strips") for at in held] == [48, 48, 44, 24, 20]


def test_the_iron_in_the_ore_and_charcoal_in_store_is_said_as_the_forges_line_takes_them(made: Catalogue) -> None:
    """Forty iron is 160 ore and 80 charcoal, and what is over makes none."""
    save = begun(made)
    now = save.economy.time
    stores = {**save.economy.stores, StoreId("ore"): put(units(163), now), StoreId("charcoal"): put(units(90), now)}
    assert asked(made, replace(save, economy=replace(save.economy, stores=stores)), "iron_could_make") == 40
